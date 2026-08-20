import { Component, inject, OnInit, OnDestroy, signal, computed } from '@angular/core';
import { FormBuilder, FormControl, Validators } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';
import { Location } from '@angular/common';
import { MatSnackBar } from '@angular/material/snack-bar';
import { Task } from '../../../../core/models/task.model';
import { Comment } from '../../../../core/models/comment.model';
import { TaskHistoryEntry } from '../../../../core/models/task-history.model';
import { Sprint } from '../../../../core/models/sprint.model';
import { Attachment } from '../../../../core/models/attachment.model';
import { ProjectStateService } from '../../../../core/services/project-state.service';
import { CommentService } from '../../../../core/services/comment.service';
import { TaskHistoryService } from '../../../../core/services/task-history.service';
import { AuthService } from '../../../../core/services/auth.service';
import { SprintService } from '../../../../core/services/sprint.service';
import { AttachmentService } from '../../../../core/services/attachment.service';
import { Subject, interval } from 'rxjs';
import { switchMap, takeUntil } from 'rxjs/operators';

const COMMENT_POLL_INTERVAL_MS = 15_000;

@Component({
  selector: 'app-task-detail',
  standalone: false,
  templateUrl: './task-detail.component.html',
  styleUrl: './task-detail.component.scss',
})
export class TaskDetailComponent implements OnInit, OnDestroy {
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly location = inject(Location);
  private readonly fb = inject(FormBuilder);
  readonly state = inject(ProjectStateService);
  private readonly commentService = inject(CommentService);
  private readonly historyService = inject(TaskHistoryService);
  private readonly authService = inject(AuthService);
  private readonly sprintService = inject(SprintService);
  private readonly attachmentService = inject(AttachmentService);
  private readonly snackBar = inject(MatSnackBar);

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

  // Comments / History / Attachments tab
  activeTab = signal<'comments' | 'history' | 'attachments'>('comments');
  comments = signal<Comment[]>([]);
  history = signal<TaskHistoryEntry[]>([]);
  sprints = signal<Sprint[]>([]);
  newCommentText = '';
  submittingComment = signal(false);
  loadingComments = signal(false);
  loadingHistory = signal(false);

  // Attachments
  attachments = signal<Attachment[]>([]);
  loadingAttachments = signal(false);
  uploadingAttachment = signal(false);
  attachmentError = signal<string | null>(null);
  readonly MAX_UPLOAD_BYTES = 10 * 1024 * 1024; // 10 MB

  /** Emits once on component destroy to clean up all subscriptions. */
  private readonly destroy$ = new Subject<void>();
  /** Emits to stop the current poll stream (e.g. when leaving the comments tab). */
  private readonly stopPoll$ = new Subject<void>();

  readonly currentUserId = computed(() => this.authService.currentUserValue?.id ?? 0);

  readonly createdByName = computed(() => {
    const task = this.task();
    if (!task) return '';
    return this.members().find(m => m.user_id === task.created_by)?.user.name ?? `User #${task.created_by}`;
  });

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
        this.loadComments();
        // Load sprints for project so sprint dropdown works
        this.sprintService.getSprints(this.projectId).subscribe({
          next: (list) => this.sprints.set(list),
        });
      },
      error: () => this.loading.set(false),
    });
  }

  loadComments(): void {
    this.loadingComments.set(true);
    this.commentService.getComments(this.taskId).subscribe({
      next: (list) => {
        this.comments.set(list);
        this.loadingComments.set(false);
        // Start polling only after the initial load succeeds.
        this.startCommentPolling();
      },
      error: () => this.loadingComments.set(false),
    });
  }

  private startCommentPolling(): void {
    // Cancel any existing poll for this task before starting a new one.
    this.stopPoll$.next();

    interval(COMMENT_POLL_INTERVAL_MS)
      .pipe(
        switchMap(() => this.commentService.getComments(this.taskId)),
        takeUntil(this.stopPoll$),
        takeUntil(this.destroy$),
      )
      .subscribe({
        next: (fresh) => {
          const knownIds = new Set(this.comments().map((c) => c.id));
          const newOnes = fresh.filter((c) => !knownIds.has(c.id));
          if (newOnes.length > 0) {
            this.comments.update((list) => [...list, ...newOnes]);
          }
        },
        error: () => {},
      });
  }

  loadHistory(): void {
    if (this.history().length > 0) return
    this.loadingHistory.set(true);
    this.historyService.getHistory(this.taskId).subscribe({
      next: (list) => { this.history.set(list); this.loadingHistory.set(false); },
      error: () => this.loadingHistory.set(false),
    });
  }

  switchTab(tab: 'comments' | 'history' | 'attachments'): void {
    this.activeTab.set(tab);
    if (tab === 'history') {
      this.stopPoll$.next();
      this.loadHistory();
    } else if (tab === 'attachments') {
      this.stopPoll$.next();
      this.loadAttachments();
    } else {
      this.startCommentPolling();
    }
  }

  ngOnDestroy(): void {
    this.destroy$.next();
    this.destroy$.complete();
    this.stopPoll$.complete();
  }

  submitComment(): void {
    if (!this.newCommentText.trim()) return;
    this.submittingComment.set(true);
    this.commentService.createComment(this.taskId, this.newCommentText.trim()).subscribe({
      next: (c) => {
        this.comments.update(list => [...list, c]);
        this.newCommentText = '';
        this.submittingComment.set(false);
      },
      error: () => this.submittingComment.set(false),
    });
  }

  deleteComment(commentId: number): void {
    this.commentService.deleteComment(this.taskId, commentId).subscribe({
      next: () => this.comments.update(list => list.filter(c => c.id !== commentId)),
    });
  }

  historyLabel(entry: TaskHistoryEntry): string {
    const field = entry.field_name.replace(/_/g, ' ');
    const oldV = entry.old_value ?? 'None';
    const newV = entry.new_value ?? 'None';
    return `changed ${field} from "${oldV}" to "${newV}"`;
  }

  relativeTime(iso: string): string {
    const diff = Date.now() - new Date(iso).getTime();
    const mins = Math.floor(diff / 60_000);
    if (mins < 1) return 'just now';
    if (mins < 60) return `${mins}m ago`;
    const hrs = Math.floor(mins / 60);
    if (hrs < 24) return `${hrs}h ago`;
    return `${Math.floor(hrs / 24)}d ago`;
  }

  initials(name: string | null | undefined): string {
    if (!name) return '?';
    return name.split(' ').map((w: string) => w[0]).join('').toUpperCase().slice(0, 2);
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

  onSprintChangeById(value: string | number): void {
    const sprintId = value === '' || value === null || value === undefined ? null : Number(value);
    this.sprintService.moveTaskToSprint(this.taskId, sprintId).subscribe({
      next: (updated) => {
        this.state.selectedTask.update(t => t ? { ...t, sprint_id: updated.sprint_id } : t);
      },
    });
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


  loadAttachments(): void {
    if (this.loadingAttachments()) return;
    this.loadingAttachments.set(true);
    this.attachmentService.getAttachments(this.taskId).subscribe({
      next: (list) => { this.attachments.set(list); this.loadingAttachments.set(false); },
      error: () => this.loadingAttachments.set(false),
    });
  }

  onFileSelected(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];
    if (!file) return;
    // Reset so selecting the same file again triggers change.
    input.value = '';
    this.startUpload(file);
  }

  private startUpload(file: File): void {
    this.attachmentError.set(null);
    if (file.size > this.MAX_UPLOAD_BYTES) {
      this.attachmentError.set(`File exceeds 10 MB limit (${this.formatFileSize(file.size)}).`);
      return;
    }
    this.uploadingAttachment.set(true);
    this.attachmentService.uploadAttachment(this.taskId, file).subscribe({
      next: (attachment) => {
        this.attachments.update(list => [...list, attachment]);
        this.uploadingAttachment.set(false);
      },
      error: (err) => {
        this.uploadingAttachment.set(false);
        const msg = err?.error?.detail ?? err?.message ?? 'Upload failed.';
        this.attachmentError.set(msg);
        this.snackBar.open(msg, 'Dismiss', { duration: 5000 });
      },
    });
  }

  deleteAttachmentItem(id: number): void {
    this.attachmentService.deleteAttachment(id).subscribe({
      next: () => this.attachments.update(list => list.filter(a => a.id !== id)),
      error: (err) => {
        const msg = err?.error?.detail ?? 'Delete failed.';
        this.snackBar.open(msg, 'Dismiss', { duration: 4000 });
      },
    });
  }

  canDeleteAttachment(a: Attachment): boolean {
    const uid = this.currentUserId();
    const projectOwnerId = this.project()?.created_by;
    return a.uploaded_by === uid || projectOwnerId === uid;
  }

  uploaderName(uploadedBy: number): string {
    return this.members().find(m => m.user_id === uploadedBy)?.user.name ?? `User #${uploadedBy}`;
  }

  formatFileSize(bytes: number): string {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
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

  goBack(): void { this.location.back(); }

  goToTask(id: number): void {
    this.router.navigate(['/projects', this.projectId, 'tasks', id]);
  }

  memberName(id: number | null | undefined): string {
    if (!id) return '';
    return this.members().find(m => m.user_id === id)?.user.name ?? '';
  }

  formatDate(iso: string | null | undefined): string {
    if (!iso) return '';
    return iso.slice(0, 10);
  }
}
