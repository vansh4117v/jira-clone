import { Component, inject, OnInit, signal, computed } from '@angular/core';
import { FormBuilder, FormControl, Validators } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';
import { Task } from '../../core/models/task.model';
import { ProjectStateService } from '../../core/services/project-state.service';

@Component({
  selector: 'app-task-detail',
  standalone: false,
  templateUrl: './task-detail.component.html',
  styleUrl: './task-detail.component.scss',
})
export class TaskDetailComponent implements OnInit {
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly fb = inject(FormBuilder);
  readonly state = inject(ProjectStateService);

  projectId = 0;
  taskId = 0;
  loading = signal(true);
  saving = signal(false);
  confirmDelete = signal(false);
  deleting = signal(false);

  // Delegated signals from ProjectStateService
  readonly project = this.state.project;
  readonly task = this.state.selectedTask;
  readonly members = this.state.members;
  readonly projectLabels = this.state.labels;

  // Label popover state
  showLabelPopover = signal(false);
  showCreateLabelInPopover = signal(false);
  popoverLabelName = '';
  popoverLabelColor = '#4C9AFF';

  readonly PRESET_COLORS = ['#4C9AFF', '#36B37E', '#FFAB00', '#FF5630', '#6554C0', '#00B8D9', '#FF7452', '#42526E'];

  // Inline title editing
  editingTitle = signal(false);
  titleControl = new FormControl('', [Validators.required]);

  // New subtask
  addingSubtask = signal(false);
  subtaskForm = this.fb.group({
    title: ['', Validators.required],
    description: ['']
  });

  readonly priorities = ['low', 'medium', 'high', 'urgent'];
  readonly statuses   = ['todo', 'in_progress', 'done'];

  subtasksDonePercent = computed(() => {
    const t = this.task();
    if (!t || !t.children || t.children.length === 0) return 0;
    const done = t.children.filter(c => c.status === 'done').length;
    return Math.round((done / t.children.length) * 100);
  });

  donePercent = computed(() => {
    const t = this.task();
    if (!t || !t.children || t.children.length === 0) return 0;
    const count = t.children.filter(c => c.status === 'done').length;
    return (count / t.children.length) * 100;
  });

  progPercent = computed(() => {
    const t = this.task();
    if (!t || !t.children || t.children.length === 0) return 0;
    const count = t.children.filter(c => c.status === 'in_progress').length;
    return (count / t.children.length) * 100;
  });

  todoPercent = computed(() => {
    const t = this.task();
    if (!t || !t.children || t.children.length === 0) return 0;
    const count = t.children.filter(c => c.status === 'todo').length;
    return (count / t.children.length) * 100;
  });

  ngOnInit(): void {
    this.projectId = Number(this.route.snapshot.paramMap.get('id'));
    if (!this.state.project() || this.state.currentProjectId() !== this.projectId) {
      this.state.loadProject(this.projectId);
    }
    this.route.paramMap.subscribe(params => {
      this.taskId = Number(params.get('taskId'));
      this.loadTask();
    });
  }

  loadTask(): void {
    this.loading.set(true);
    this.state.loadTaskDetail(this.taskId).subscribe({
      next: (t) => {
        this.titleControl.setValue(t.title);
        this.loading.set(false);
      },
      error: () => this.loading.set(false),
    });
  }

  toggleLabelPopover(): void {
    this.showLabelPopover.update(v => !v);
    this.showCreateLabelInPopover.set(false);
  }

  attachLabel(labelId: number): void {
    this.state.attachLabelToTask(this.taskId, labelId).subscribe({
      next: () => this.showLabelPopover.set(false)
    });
  }

  detachLabel(labelId: number): void {
    this.state.detachLabelFromTask(this.taskId, labelId).subscribe();
  }

  createAndAttachLabel(): void {
    if (!this.popoverLabelName.trim()) return;
    this.state.createLabel(this.popoverLabelName.trim(), this.popoverLabelColor).subscribe({
      next: (label) => {
        this.attachLabel(label.id);
        this.popoverLabelName = '';
        this.showCreateLabelInPopover.set(false);
      }
    });
  }

  patch(data: Record<string, unknown>): void {
    this.saving.set(true);
    this.state.updateTask(this.taskId, data).subscribe({
      next: () => this.saving.set(false),
      error: () => this.saving.set(false),
    });
  }

  startEditTitle(): void {
    this.titleControl.setValue(this.task()?.title ?? '');
    this.editingTitle.set(true);
  }

  saveTitle(): void {
    if (!this.titleControl.value?.trim()) return;
    this.editingTitle.set(false);
    this.patch({ title: this.titleControl.value.trim() });
  }

  cancelTitle(): void {
    this.editingTitle.set(false);
    this.titleControl.setValue(this.task()?.title ?? '');
  }

  onDescriptionBlur(event: Event): void {
    const value = (event.target as HTMLTextAreaElement).value;
    if (value !== (this.task()?.description ?? '')) {
      this.patch({ description: value || null });
    }
  }

  onStatusChange(event: Event): void {
    this.patch({ status: (event.target as HTMLSelectElement).value });
  }

  onPriorityChange(event: Event): void {
    this.patch({ priority: (event.target as HTMLSelectElement).value });
  }

  onAssigneeSelect(val: any): void {
    const assigneeId = val ? Number(val) : null;
    if (assigneeId !== (this.task()?.assignee_id ?? null)) {
      this.patch({ assignee_id: assigneeId });
    }
  }

  onDueDateChange(event: Event): void {
    const val = (event.target as HTMLInputElement).value;
    this.patch({ due_date: val || null });
  }

  onSubtaskStatusChange(event: { task: Task; status: string }): void {
    this.state.updateSubtaskStatus(this.taskId, event.task.id, event.status).subscribe();
  }

  submitSubtask(): void {
    if (this.subtaskForm.invalid) return;
    const { title, description } = this.subtaskForm.value;
    if (!title?.trim()) return;
    
    this.addingSubtask.set(true);
    this.state.createSubtask(this.taskId, title.trim(), description?.trim()).subscribe({
      next: () => {
        this.subtaskForm.reset({ title: '', description: '' });
        this.addingSubtask.set(false);
      },
      error: () => this.addingSubtask.set(false),
    });
  }

  detachSubtask(): void {
    if (!this.task()?.parent_id) return;
    this.patch({ parent_id: null });
  }

  requestDelete(): void { this.confirmDelete.set(true); }
  cancelDelete():  void { this.confirmDelete.set(false); }

  doDelete(): void {
    this.deleting.set(true);
    this.state.deleteTask(this.taskId).subscribe({
      next: () => this.router.navigate(['/projects', this.projectId]),
      error: () => this.deleting.set(false),
    });
  }

  goBack(): void { this.router.navigate(['/projects', this.projectId]); }

  goToTask(id: number): void {
    this.router.navigate(['/projects', this.projectId, 'tasks', id]);
  }

  memberName(id: number | null | undefined): string {
    if (!id) return '';
    return this.members().find(m => m.user_id === id)?.user.name ?? '';
  }

  initials(name: string): string {
    if (!name) return '?';
    return name.split(' ').map((w: string) => w[0]).join('').toUpperCase().slice(0, 2);
  }

  formatDate(iso: string | null | undefined): string {
    if (!iso) return '';
    return iso.slice(0, 10);
  }
}
