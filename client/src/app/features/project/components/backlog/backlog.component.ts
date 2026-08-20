import { Component, inject, OnInit, signal, computed } from '@angular/core';
import { FormBuilder, Validators } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';
import { forkJoin } from 'rxjs';
import { Sprint } from '../../../../core/models/sprint.model';
import { Task } from '../../../../core/models/task.model';
import { SprintService } from '../../../../core/services/sprint.service';
import { TaskService } from '../../../../core/services/task.service';
import { ProjectStateService } from '../../../../core/services/project-state.service';

export interface SprintWithTasks extends Sprint {
  tasks: Task[];
  collapsed: boolean;
}

@Component({
  selector: 'app-backlog',
  standalone: false,
  templateUrl: './backlog.component.html',
  styleUrl: './backlog.component.scss',
})
export class BacklogComponent implements OnInit {
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly fb = inject(FormBuilder);
  private readonly sprintService = inject(SprintService);
  private readonly taskService = inject(TaskService);
  readonly state = inject(ProjectStateService);

  projectId = 0;
  sprintsWithTasks = signal<SprintWithTasks[]>([]);
  backlogTasks = signal<Task[]>([]);
  loading = signal(true);
  error = signal<string | null>(null);

  showCreateForm = signal(false);
  creatingSprint = signal(false);
  createError = signal<string | null>(null);

  sprintForm = this.fb.group({
    name: ['', Validators.required],
    goal: [''],
    start_date: ['', Validators.required],
    end_date: ['', Validators.required],
  });

  movingTaskId = signal<number | null>(null);
  confirmCompleteId = signal<number | null>(null);

  readonly members = this.state.members;
  readonly project = this.state.project;

  // Analytics computed from active sprint
  readonly activeSprint = computed(() =>
    this.sprintsWithTasks().find(s => s.status === 'active') ?? null
  );

  readonly activeSprintDone = computed(() =>
    this.activeSprint()?.tasks.filter(t => t.status === 'done').length ?? 0
  );

  readonly activeSprintTotal = computed(() =>
    this.activeSprint()?.tasks.length ?? 0
  );

  readonly activeSprintProgress = computed(() => {
    const total = this.activeSprintTotal();
    return total === 0 ? 0 : Math.round((this.activeSprintDone() / total) * 100);
  });

  readonly activeSprintDaysLeft = computed(() => {
    const sprint = this.activeSprint();
    if (!sprint) return null;
    const end = new Date(sprint.end_date);
    const now = new Date();
    const diff = Math.ceil((end.getTime() - now.getTime()) / 86_400_000);
    return diff;
  });

  readonly activeSprintTodo = computed(() =>
    this.activeSprint()?.tasks.filter(t => t.status === 'todo').length ?? 0
  );
  readonly activeSprintInProgress = computed(() =>
    this.activeSprint()?.tasks.filter(t => t.status === 'in_progress').length ?? 0
  );

  readonly allSprints = computed(() =>
    this.sprintsWithTasks().filter(s => s.status !== 'completed')
  );

  readonly completedSprints = computed(() =>
    this.sprintsWithTasks().filter(s => s.status === 'completed')
  );

  ngOnInit(): void {
    this.projectId = Number(this.route.snapshot.paramMap.get('id'));
    if (!this.state.project() || this.state.currentProjectId() !== this.projectId) {
      this.state.loadProject(this.projectId);
    }
    this.loadAll();
  }

  loadAll(): void {
    this.loading.set(true);
    this.error.set(null);

    forkJoin({
      sprints: this.sprintService.getSprints(this.projectId),
      tasks: this.taskService.getTasks(this.projectId, { include_subtasks: false }),
      backlog: this.sprintService.getBacklog(this.projectId),
    }).subscribe({
      next: ({ sprints, tasks, backlog }) => {
        // Group tasks by sprint_id
        const tasksBySprint = new Map<number, Task[]>();
        tasks.forEach(t => {
          if (t.sprint_id) {
            const list = tasksBySprint.get(t.sprint_id) ?? [];
            list.push(t);
            tasksBySprint.set(t.sprint_id, list);
          }
        });

        const sprintsWithTasks: SprintWithTasks[] = sprints.map(s => ({
          ...s,
          tasks: tasksBySprint.get(s.id) ?? [],
          collapsed: s.status === 'completed',
        }));

        this.sprintsWithTasks.set(sprintsWithTasks);
        this.backlogTasks.set(backlog);
        this.loading.set(false);
      },
      error: (err) => {
        this.error.set(err?.error?.detail || 'Failed to load data');
        this.loading.set(false);
      },
    });
  }

  toggleSprint(sprint: SprintWithTasks): void {
    this.sprintsWithTasks.update(list =>
      list.map(s => s.id === sprint.id ? { ...s, collapsed: !s.collapsed } : s)
    );
  }

  openCreateForm(): void {
    this.sprintForm.reset();
    this.createError.set(null);
    this.showCreateForm.set(true);
  }

  closeCreateForm(): void { this.showCreateForm.set(false); }

  submitCreateSprint(): void {
    if (this.sprintForm.invalid) { this.sprintForm.markAllAsTouched(); return; }
    const v = this.sprintForm.value;
    this.creatingSprint.set(true);
    this.createError.set(null);

    this.sprintService.createSprint(this.projectId, {
      name: v.name!,
      goal: v.goal || undefined,
      start_date: v.start_date!,
      end_date: v.end_date!,
    }).subscribe({
      next: (sprint) => {
        this.sprintsWithTasks.update(list => [...list, { ...sprint, tasks: [], collapsed: false }]);
        this.creatingSprint.set(false);
        this.closeCreateForm();
      },
      error: (err) => {
        this.createError.set(err?.error?.detail || 'Failed to create sprint');
        this.creatingSprint.set(false);
      },
    });
  }

  startSprint(sprint: SprintWithTasks): void {
    this.error.set(null);
    this.sprintService.startSprint(sprint.id).subscribe({
      next: (updated) => {
        this.sprintsWithTasks.update(list =>
          list.map(s => s.id === updated.id ? { ...s, ...updated } : s)
        );
      },
      error: (err) => this.error.set(err?.error?.detail || 'Failed to start sprint'),
    });
  }

  requestCompleteSprint(sprint: SprintWithTasks): void {
    this.confirmCompleteId.set(sprint.id);
  }

  cancelComplete(): void { this.confirmCompleteId.set(null); }

  completeSprint(sprint: SprintWithTasks): void {
    this.confirmCompleteId.set(null);
    this.sprintService.completeSprint(sprint.id).subscribe({
      next: (updated) => {
        // Mark completed + reload backlog (unfinished tasks return here)
        this.sprintsWithTasks.update(list =>
          list.map(s => s.id === updated.id ? { ...s, ...updated, collapsed: true } : s)
        );
        this.sprintService.getBacklog(this.projectId).subscribe({
          next: (tasks) => this.backlogTasks.set(tasks),
        });
      },
      error: (err) => this.error.set(err?.error?.detail || 'Failed to complete sprint'),
    });
  }

  deleteSprint(sprint: SprintWithTasks): void {
    if (!confirm(`Delete "${sprint.name}"? Tasks will return to backlog.`)) return;
    this.sprintService.deleteSprint(sprint.id).subscribe({
      next: () => {
        this.sprintsWithTasks.update(list => list.filter(s => s.id !== sprint.id));
        this.sprintService.getBacklog(this.projectId).subscribe({
          next: (tasks) => this.backlogTasks.set(tasks),
        });
      },
      error: (err) => this.error.set(err?.error?.detail || 'Failed to delete sprint'),
    });
  }

  moveTaskToSprint(task: Task, sprintIdStr: string): void {
    const sprintId = sprintIdStr === '' ? null : Number(sprintIdStr);
    if (sprintId === task.sprint_id) return;
    this.movingTaskId.set(task.id);

    this.sprintService.moveTaskToSprint(task.id, sprintId).subscribe({
      next: (updatedTask) => {
        // Remove from backlog
        this.backlogTasks.update(list => list.filter(t => t.id !== task.id));

        if (sprintId !== null) {
          // Add to target sprint tasks
          this.sprintsWithTasks.update(list =>
            list.map(s => {
              if (s.id === sprintId) {
                return { ...s, task_count: s.task_count + 1, tasks: [...s.tasks, { ...task, sprint_id: sprintId }] };
              }
              return s;
            })
          );
        }
        this.movingTaskId.set(null);
      },
      error: (err) => {
        this.error.set(err?.error?.detail || 'Failed to move task');
        this.movingTaskId.set(null);
      },
    });
  }

  removeTaskFromSprint(task: Task, sprint: SprintWithTasks): void {
    this.sprintService.moveTaskToSprint(task.id, null).subscribe({
      next: (updated) => {
        this.sprintsWithTasks.update(list =>
          list.map(s => s.id === sprint.id
            ? { ...s, task_count: s.task_count - 1, tasks: s.tasks.filter(t => t.id !== task.id) }
            : s
          )
        );
        this.backlogTasks.update(list => [...list, { ...task, sprint_id: null }]);
      },
      error: (err) => this.error.set(err?.error?.detail || 'Failed to remove task from sprint'),
    });
  }

  goToTask(taskId: number): void {
    this.router.navigate(['/projects', this.projectId, 'tasks', taskId]);
  }

  statusDoneCount(tasks: Task[]): number {
    return tasks.filter(t => t.status === 'done').length;
  }

  sprintProgress(sprint: SprintWithTasks): number {
    if (!sprint.tasks.length) return 0;
    return Math.round((sprint.tasks.filter(t => t.status === 'done').length / sprint.tasks.length) * 100);
  }

  daysLeft(sprint: SprintWithTasks): number {
    const end = new Date(sprint.end_date);
    return Math.ceil((end.getTime() - Date.now()) / 86_400_000);
  }

  memberName(id: number | null | undefined): string {
    if (!id) return '';
    return this.members().find(m => m.user_id === id)?.user.name ?? '';
  }

  plannedSprintsForMove(task: Task): SprintWithTasks[] {
    return this.sprintsWithTasks().filter(s => s.status !== 'completed' && s.id !== task.sprint_id);
  }
}
