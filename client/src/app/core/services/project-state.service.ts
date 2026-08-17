import { inject, Injectable, signal, computed } from '@angular/core';
import { forkJoin, Observable, Subject, tap, debounceTime, distinctUntilChanged, switchMap, of, catchError, throwError } from 'rxjs';
import { Project } from '../models/project.model';
import { Task, Label } from '../models/task.model';
import { ProjectService, ProjectMember } from './project.service';
import { TaskService, TaskCreateData, TaskWithSubtasks } from './task.service';
import { LabelService } from './label.service';

@Injectable({ providedIn: 'root' })
export class ProjectStateService {
  private readonly projectService = inject(ProjectService);
  private readonly taskService = inject(TaskService);
  private readonly labelService = inject(LabelService);

  readonly currentProjectId = signal<number | null>(null);
  readonly project = signal<Project | null>(null);
  readonly rawTasks = signal<Task[]>([]);
  readonly members = signal<ProjectMember[]>([]);
  readonly labels = signal<Label[]>([]);
  readonly loading = signal<boolean>(true);
  readonly error = signal<string | null>(null);

  // Active selected task detail state
  readonly selectedTask = signal<TaskWithSubtasks | null>(null);

  // Filter signals
  readonly filterAssignee = signal<number | null>(null);
  readonly filterPriority = signal<string | null>(null);
  readonly filterLabel = signal<number | null>(null);

  // Search signals
  readonly searchQuery = signal<string>('');
  readonly searchResults = signal<Task[]>([]);
  readonly searchLoading = signal<boolean>(false);
  readonly searchActive = signal<boolean>(false);
  private readonly searchSubject = new Subject<string>();

  // Derived filtered tasks
  readonly filteredTasks = computed(() => {
    let list = this.rawTasks();
    const assignee = this.filterAssignee();
    const priority = this.filterPriority();
    const label = this.filterLabel();

    if (assignee !== null) {
      list = list.filter(t => t.assignee_id === assignee);
    }
    if (priority !== null) {
      list = list.filter(t => t.priority === priority);
    }
    if (label !== null) {
      list = list.filter(t => t.labels?.some(l => l.id === label));
    }
    return list;
  });

  // Derived hierarchical task tree
  readonly tasks = computed(() => this.buildTaskTree(this.filteredTasks()));

  // Derived tasks by status
  readonly todo = computed(() => this.tasks().filter(t => t.status === 'todo'));
  readonly inProgress = computed(() => this.tasks().filter(t => t.status === 'in_progress'));
  readonly done = computed(() => this.tasks().filter(t => t.status === 'done'));

  loadProject(projectId: number): void {
    if (this.currentProjectId() !== projectId) {
      this.resetState();
      this.currentProjectId.set(projectId);
      this.setupSearchPipeline(projectId);
    }
    this.loading.set(true);
    this.error.set(null);

    forkJoin({
      project: this.projectService.getProject(projectId),
      members: this.projectService.getMembers(projectId),
      labels: this.labelService.getLabels(projectId),
    }).subscribe({
      next: ({ project, members, labels }) => {
        this.project.set(project);
        this.members.set(members);
        this.labels.set(labels);
        this.loading.set(false);
      },
      error: (err) => {
        this.error.set(err?.error?.detail || 'Failed to load project');
        this.loading.set(false);
      },
    });

    this.refreshTasks();
  }

  private setupSearchPipeline(projectId: number): void {
    this.searchSubject.pipe(
      debounceTime(300),
      distinctUntilChanged(),
      switchMap(q => {
        if (!q.trim()) {
          this.searchResults.set([]);
          this.searchLoading.set(false);
          this.searchActive.set(false);
          return of([]);
        }
        this.searchLoading.set(true);
        this.searchActive.set(true);
        return this.taskService.searchTasks(projectId, q);
      }),
    ).subscribe({
      next: results => {
        this.searchResults.set(results);
        this.searchLoading.set(false);
      },
      error: () => {
        this.searchLoading.set(false);
      }
    });
  }

  setSearchQuery(q: string): void {
    this.searchQuery.set(q);
    if (!q.trim()) {
      this.searchActive.set(false);
      this.searchResults.set([]);
    }
    this.searchSubject.next(q);
  }

  clearSearch(): void {
    this.searchQuery.set('');
    this.searchResults.set([]);
    this.searchActive.set(false);
    this.searchLoading.set(false);
  }

  loadTaskDetail(taskId: number): Observable<TaskWithSubtasks> {
    return this.taskService.getTask(taskId).pipe(
      tap(task => this.selectedTask.set(task))
    );
  }

  refreshTasks(): void {
    const projectId = this.currentProjectId();
    if (!projectId) return;

    this.taskService.getTasks(projectId, { include_subtasks: true }).subscribe({
      next: (allTasks) => {
        this.rawTasks.set(allTasks);
      },
      error: (err) => {
        this.error.set(err?.error?.detail || 'Failed to refresh tasks');
      }
    });
  }

  setFilterAssignee(val: number | null): void {
    this.filterAssignee.set(val);
  }

  setFilterPriority(val: string | null): void {
    this.filterPriority.set(val);
  }

  setFilterLabel(val: number | null): void {
    this.filterLabel.set(val);
  }

  resetFilters(): void {
    this.filterAssignee.set(null);
    this.filterPriority.set(null);
    this.filterLabel.set(null);
  }

  createTask(data: TaskCreateData): Observable<Task> {
    const projectId = this.currentProjectId()!;
    return this.taskService.createTask(projectId, data).pipe(
      tap(newTask => {
        this.rawTasks.update(tasks => [...tasks, newTask]);
      })
    );
  }

  updateTask(taskId: number, data: Partial<TaskCreateData>): Observable<Task> {
    return this.taskService.updateTask(taskId, data).pipe(
      tap(updated => {
        this.rawTasks.update(tasks => tasks.map(t => t.id === taskId ? { ...t, ...updated } : t));
        if (this.selectedTask()?.id === taskId) {
          this.selectedTask.update(t => t ? { ...t, ...updated } : t);
        }
      })
    );
  }

  updateTaskStatus(taskId: number, status: string): Observable<Task> {
    // Snapshot previous state for rollback
    const previous = this.rawTasks();
    // Optimistic: mutate signal immediately
    this.rawTasks.update(tasks =>
      tasks.map(t => t.id === taskId ? { ...t, status: status as Task['status'] } : t)
    );

    return this.taskService.updateTask(taskId, { status }).pipe(
      tap(updated => {
        // Sync any server-side fields (updated_at, etc.) that came back
        this.rawTasks.update(tasks =>
          tasks.map(t => t.id === taskId ? { ...t, ...updated } : t)
        );
      }),
      catchError(err => {
        // Revert to pre-optimistic snapshot
        this.rawTasks.set(previous);
        return throwError(() => err);
      })
    );
  }

  deleteTask(taskId: number): Observable<Task> {
    return this.taskService.deleteTask(taskId).pipe(
      tap(deleted => {
        this.rawTasks.update(tasks => tasks.filter(t => t.id !== taskId && t.parent_id !== taskId));
        if (this.selectedTask()?.id === taskId) {
          this.selectedTask.set(null);
        }
      })
    );
  }

  attachLabelToTask(taskId: number, labelId: number): Observable<Task> {
    return this.labelService.attachLabel(taskId, labelId).pipe(
      tap(() => {
        const label = this.labels().find(l => l.id === labelId);
        if (!label) return;

        this.rawTasks.update(tasks => tasks.map(t => {
          if (t.id !== taskId) return t;
          const currentLabels = t.labels || [];
          if (currentLabels.some(l => l.id === labelId)) return t;
          return { ...t, labels: [...currentLabels, label] };
        }));

        if (this.selectedTask()?.id === taskId) {
          this.selectedTask.update(t => {
            if (!t) return t;
            const current = t.labels || [];
            if (current.some(l => l.id === labelId)) return t;
            return { ...t, labels: [...current, label] };
          });
        }
      })
    );
  }

  detachLabelFromTask(taskId: number, labelId: number): Observable<Task> {
    return this.labelService.detachLabel(taskId, labelId).pipe(
      tap(() => {
        this.rawTasks.update(tasks => tasks.map(t => {
          if (t.id !== taskId) return t;
          return { ...t, labels: (t.labels || []).filter(l => l.id !== labelId) };
        }));

        if (this.selectedTask()?.id === taskId) {
          this.selectedTask.update(t => {
            if (!t) return t;
            return { ...t, labels: (t.labels || []).filter(l => l.id !== labelId) };
          });
        }
      })
    );
  }

  createSubtask(parentTaskId: number, title: string, description?: string): Observable<Task> {
    const projectId = this.currentProjectId()!;
    return this.taskService.createTask(projectId, {
      title,
      description,
      parent_id: parentTaskId,
      status: 'todo'
    }).pipe(
      tap(subtask => {
        this.rawTasks.update(tasks => [...tasks, subtask]);
        if (this.selectedTask()?.id === parentTaskId) {
          this.selectedTask.update(t => t ? { ...t, children: [...(t.children || []), subtask] } : t);
        }
      })
    );
  }

  updateSubtaskStatus(parentTaskId: number, subtaskId: number, status: string): Observable<Task> {
    return this.taskService.updateTask(subtaskId, { status }).pipe(
      tap(updated => {
        this.rawTasks.update(tasks => tasks.map(t => t.id === subtaskId ? { ...t, ...updated } : t));
        if (this.selectedTask()?.id === parentTaskId) {
          this.selectedTask.update(t => t ? {
            ...t,
            children: (t.children || []).map(c => c.id === subtaskId ? { ...c, ...updated } : c),
          } : t);
        }
      })
    );
  }

  createLabel(name: string, color: string): Observable<Label> {
    const projectId = this.currentProjectId()!;
    return this.labelService.createLabel(projectId, name, color).pipe(
      tap(label => {
        this.labels.update(ls => [...ls, label]);
      })
    );
  }

  deleteLabel(labelId: number): Observable<Label> {
    return this.labelService.deleteLabel(labelId).pipe(
      tap(() => {
        this.labels.update(ls => ls.filter(l => l.id !== labelId));
        if (this.filterLabel() === labelId) {
          this.filterLabel.set(null);
        }
        this.rawTasks.update(tasks => tasks.map(t => ({
          ...t,
          labels: (t.labels || []).filter(l => l.id !== labelId)
        })));
      })
    );
  }

  resetState(): void {
    this.currentProjectId.set(null);
    this.project.set(null);
    this.rawTasks.set([]);
    this.members.set([]);
    this.labels.set([]);
    this.loading.set(false);
    this.error.set(null);
    this.selectedTask.set(null);
    this.resetFilters();
    this.clearSearch();
  }

  private buildTaskTree(tasks: Task[]): Task[] {
    const taskMap = new Map<number, Task>();
    tasks.forEach(t => {
      taskMap.set(t.id, { ...t, children: [] });
    });
    const roots: Task[] = [];
    tasks.forEach(t => {
      const copy = taskMap.get(t.id)!;
      if (t.parent_id && taskMap.has(t.parent_id)) {
        taskMap.get(t.parent_id)!.children!.push(copy);
      } else {
        roots.push(copy);
      }
    });
    return roots;
  }
}

