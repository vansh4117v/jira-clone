import { Component, inject, OnInit, signal } from '@angular/core';
import { FormBuilder, Validators } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';
import { Task } from '../../../../core/models/task.model';
import { ProjectService } from '../../../../core/services/project.service';
import { ProjectStateService } from '../../../../core/services/project-state.service';

@Component({
  selector: 'app-project-detail',
  standalone: false,
  templateUrl: './project-detail.component.html',
  styleUrl: './project-detail.component.scss',
})
export class ProjectDetailComponent implements OnInit {
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly fb = inject(FormBuilder);
  private readonly projectService = inject(ProjectService);
  readonly state = inject(ProjectStateService);

  projectId = 0;

  // Delegated signals from ProjectStateService
  readonly project = this.state.project;
  readonly members = this.state.members;
  readonly projectLabels = this.state.labels;
  readonly loading = this.state.loading;

  // Filter getters & setters for [(ngModel)] template compatibility
  get filterAssignee(): number | null { return this.state.filterAssignee(); }
  set filterAssignee(val: number | null) { this.state.setFilterAssignee(val); }

  get filterPriority(): string | null { return this.state.filterPriority(); }
  set filterPriority(val: string | null) { this.state.setFilterPriority(val); }

  get filterLabel(): number | null { return this.state.filterLabel(); }
  set filterLabel(val: number | null) { this.state.setFilterLabel(val); }

  // Search
  get searchQuery(): string { return this.state.searchQuery(); }
  set searchQuery(val: string) { this.state.setSearchQuery(val); }

  clearSearch(): void { this.state.clearSearch(); }

  // Labels management modal
  showLabelsModal = signal(false);
  newLabelName = '';
  newLabelColor = '#4C9AFF';
  creatingLabel = signal(false);
  labelError = signal<string | null>(null);
  readonly PRESET_COLORS = ['#4C9AFF', '#36B37E', '#FFAB00', '#FF5630', '#6554C0', '#00B8D9', '#FF7452', '#42526E'];

  // Create Task Modal
  showModal = signal(false);
  modalStatus = signal('todo');
  creating = signal(false);
  createError = signal<string | null>(null);

  taskForm = this.fb.group({
    title: ['', [Validators.required]],
    description: [''],
    priority: ['medium'],
    assignee_id: [null as number | null],
    due_date: [''],
  });

  // Invite Modal
  showInviteModal = signal(false);
  inviting = signal(false);
  inviteError = signal<string | null>(null);
  inviteSuccess = signal(false);
  inviteEmail = this.fb.control('', [Validators.required, Validators.email]);

  readonly priorities = ['low', 'medium', 'high', 'urgent'];
  readonly sections = [
    { key: 'todo', label: 'To do', cls: 'todo' },
    { key: 'in_progress', label: 'In progress', cls: 'inprogress' },
    { key: 'done', label: 'Done', cls: 'done' },
  ];

  // Active View mode ('board' | 'list')
  activeView = signal<'list' | 'board'>('board');

  ngOnInit(): void {
    // this.projectId = Number(this.route.snapshot.paramMap.get('id'));
    const viewParam = this.route.snapshot.queryParamMap.get('view');
    if (viewParam === 'list' || viewParam === 'board') {
      this.activeView.set(viewParam);
    }
    // this.state.loadProject(this.projectId);
    this.route.paramMap.subscribe(params => {
      const id = Number(params.get('id'));
      if (!isNaN(id)) {
        this.projectId = id;
        this.state.loadProject(id);
      }
    });
  }

  setView(view: 'list' | 'board'): void {
    this.activeView.set(view);
    this.router.navigate([], {
      relativeTo: this.route,
      queryParams: { view },
      queryParamsHandling: 'merge',
    });
  }

  onFilterChange(): void {
    this.state.refreshTasks();
  }

  openLabelsModal(): void {
    this.newLabelName = '';
    this.newLabelColor = '#4C9AFF';
    this.labelError.set(null);
    this.showLabelsModal.set(true);
  }

  closeLabelsModal(): void {
    this.showLabelsModal.set(false);
  }

  submitCreateLabel(): void {
    if (!this.newLabelName.trim()) {
      this.labelError.set('Label name is required');
      return;
    }
    this.creatingLabel.set(true);
    this.labelError.set(null);
    this.state.createLabel(this.newLabelName.trim(), this.newLabelColor).subscribe({
      next: () => {
        this.newLabelName = '';
        this.creatingLabel.set(false);
      },
      error: (err) => {
        this.labelError.set(err?.error?.detail || 'Failed to create label');
        this.creatingLabel.set(false);
      }
    });
  }

  deleteLabel(labelId: number): void {
    this.state.deleteLabel(labelId).subscribe();
  }

  openModal(status: string): void {
    this.taskForm.reset({ priority: 'medium', assignee_id: null, due_date: '', description: '', title: '' });
    this.createError.set(null);
    this.modalStatus.set(status);
    this.showModal.set(true);
  }

  closeModal(): void {
    this.showModal.set(false);
  }

  submitTask(): void {
    if (this.taskForm.invalid) {
      this.taskForm.markAllAsTouched();
      return;
    }
    this.creating.set(true);
    this.createError.set(null);

    const v = this.taskForm.value;
    const data = {
      title: v.title!,
      description: v.description || undefined,
      priority: v.priority || 'medium',
      assignee_id: v.assignee_id || null,
      due_date: v.due_date || null,
      status: this.modalStatus(),
    };

    this.state.createTask(data).subscribe({
      next: () => {
        this.creating.set(false);
        this.closeModal();
      },
      error: (err: { error?: { detail?: string } }) => {
        this.createError.set(err?.error?.detail ?? 'Failed to create task.');
        this.creating.set(false);
      },
    });
  }

  openInviteModal(): void {
    this.inviteEmail.reset();
    this.inviteError.set(null);
    this.inviteSuccess.set(false);
    this.showInviteModal.set(true);
  }

  closeInviteModal(): void {
    this.showInviteModal.set(false);
  }

  submitInvite(): void {
    if (this.inviteEmail.invalid) {
      this.inviteEmail.markAsTouched();
      return;
    }
    this.inviting.set(true);
    this.inviteError.set(null);
    this.projectService.inviteMember(this.projectId, this.inviteEmail.value!).subscribe({
      next: () => {
        this.inviting.set(false);
        this.inviteSuccess.set(true);
        setTimeout(() => this.closeInviteModal(), 2000);
      },
      error: (err: { error?: { detail?: string } }) => {
        this.inviting.set(false);
        this.inviteError.set(err?.error?.detail || 'Failed to send invite');
      }
    });
  }

  onRowStatusChange(event: { task: Task; status: string }): void {
    this.state.updateTaskStatus(event.task.id, event.status).subscribe();
  }

  goToTask(taskId: number): void {
    this.router.navigate(['/projects', this.projectId, 'tasks', taskId]);
  }

  goBack(): void {
    this.router.navigate(['/dashboard']);
  }

  memberName(assigneeId: number | null | undefined): string {
    if (!assigneeId) return '';
    return this.members().find(m => m.user_id === assigneeId)?.user.name ?? '';
  }

  tasksForSection(key: string): Task[] {
    if (key === 'todo') return this.state.todo();
    if (key === 'in_progress') return this.state.inProgress();
    return this.state.done();
  }

  sectionLabel(key: string): string {
    return this.sections.find(s => s.key === key)?.label ?? key;
  }
}
