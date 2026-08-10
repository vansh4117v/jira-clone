import { Component, EventEmitter, inject, Input, Output, signal } from '@angular/core';
import { Router } from '@angular/router';
import { CdkDragDrop, moveItemInArray } from '@angular/cdk/drag-drop';
import { Task } from '../../../../core/models/task.model';
import { ProjectMember } from '../../../../core/services/project.service';
import { ProjectStateService } from '../../../../core/services/project-state.service';

@Component({
  selector: 'app-kanban-board',
  standalone: false,
  templateUrl: './kanban-board.component.html',
  styleUrl: './kanban-board.component.scss',
})
export class KanbanBoardComponent {
  private readonly router = inject(Router);
  readonly state = inject(ProjectStateService);

  @Input() projectId = 0;
  @Input() members: ProjectMember[] = [];
  @Output() createTask = new EventEmitter<string>();

  errorMessage = signal<string | null>(null);

  onCreateTask(status: string): void {
    this.createTask.emit(status);
  }

  readonly columns = [
    { id: 'todoList',       key: 'todo',        label: 'TO DO' },
    { id: 'inProgressList', key: 'in_progress', label: 'IN PROGRESS' },
    { id: 'doneList',       key: 'done',        label: 'DONE' },
  ];

  readonly connectedTo = ['todoList', 'inProgressList', 'doneList'];

  tasksForColumn(key: string): Task[] {
    if (key === 'todo')        return this.state.todo();
    if (key === 'in_progress') return this.state.inProgress();
    return this.state.done();
  }

  onDrop(event: CdkDragDrop<Task[]>, targetStatus: string): void {
    if (event.previousContainer === event.container) {
      // Reorder within the same column
      moveItemInArray(event.container.data, event.previousIndex, event.currentIndex);
      return;
    }

    // Moved to another column -> update task status
    const task = event.previousContainer.data[event.previousIndex];
    if (!task || task.status === targetStatus) return;

    const oldStatus = task.status;
    this.errorMessage.set(null);

    // Optimistically update status via state service
    this.state.updateTaskStatus(task.id, targetStatus).subscribe({
      error: (err) => {
        // Revert on error
        this.state.updateTaskStatus(task.id, oldStatus).subscribe();
        this.errorMessage.set(err?.error?.detail || `Failed to move TSK-${task.id} to ${targetStatus}`);
        setTimeout(() => this.errorMessage.set(null), 4000);
      }
    });
  }

  goToTask(taskId: number): void {
    this.router.navigate(['/projects', this.projectId, 'tasks', taskId]);
  }

  memberName(assigneeId: number | null | undefined): string {
    if (!assigneeId) return '';
    return this.members.find(m => m.user_id === assigneeId)?.user.name ?? '';
  }

  subtaskCountText(task: Task): string | null {
    if (!task.children || task.children.length === 0) return null;
    const doneCount = task.children.filter(c => c.status === 'done').length;
    return `${doneCount}/${task.children.length}`;
  }

  formatDueDate(dateStr: string | null | undefined): string {
    if (!dateStr) return '';
    try {
      const d = new Date(dateStr);
      return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
    } catch {
      return dateStr;
    }
  }
}
