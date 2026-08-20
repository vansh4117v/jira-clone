import { Component, inject, OnInit, signal } from '@angular/core';
import { FormBuilder, Validators } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';
import { forkJoin } from 'rxjs';
import { Project } from '../../../../core/models/project.model';
import { Label } from '../../../../core/models/task.model';
import { ProjectMember, ProjectService } from '../../../../core/services/project.service';
import { LabelService } from '../../../../core/services/label.service';

@Component({
  selector: 'app-project-settings',
  standalone: false,
  templateUrl: './project-settings.component.html',
  styleUrl: './project-settings.component.scss'
})
export class ProjectSettingsComponent implements OnInit {
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly fb = inject(FormBuilder);
  private readonly projectService = inject(ProjectService);
  private readonly labelService = inject(LabelService);

  projectId = 0;
  project = signal<Project | null>(null);
  members = signal<ProjectMember[]>([]);
  labels = signal<Label[]>([]);
  loading = signal(true);
  activeTab = signal<'details' | 'members' | 'labels'>('details');

  // Details form
  detailsForm = this.fb.group({
    name: ['', [Validators.required]],
    description: ['']
  });
  savingDetails = signal(false);
  detailsSuccess = signal(false);
  detailsError = signal<string | null>(null);

  // Invite member form
  inviteEmail = this.fb.control('', [Validators.required, Validators.email]);
  inviting = signal(false);
  inviteSuccess = signal(false);
  inviteError = signal<string | null>(null);

  // Labels form
  newLabelName = '';
  newLabelColor = '#4C9AFF';
  creatingLabel = signal(false);
  labelError = signal<string | null>(null);

  readonly PRESET_COLORS = ['#4C9AFF', '#36B37E', '#FFAB00', '#FF5630', '#6554C0', '#00B8D9', '#FF7452', '#42526E'];

  ngOnInit(): void {
    this.projectId = Number(this.route.snapshot.paramMap.get('id'));
    this.loadData();
  }

  loadData(): void {
    this.loading.set(true);
    forkJoin({
      project: this.projectService.getProject(this.projectId),
      members: this.projectService.getMembers(this.projectId),
      labels: this.labelService.getLabels(this.projectId)
    }).subscribe({
      next: ({ project, members, labels }) => {
        this.project.set(project);
        this.members.set(members);
        this.labels.set(labels);
        this.detailsForm.patchValue({
          name: project.name,
          description: project.description || ''
        });
        this.loading.set(false);
      },
      error: () => this.loading.set(false)
    });
  }

  saveDetails(): void {
    if (this.detailsForm.invalid) {
      this.detailsForm.markAllAsTouched();
      return;
    }
    this.savingDetails.set(true);
    this.detailsError.set(null);
    this.detailsSuccess.set(false);

    const val = this.detailsForm.value;
    this.projectService.updateProject(this.projectId, {
      name: val.name!,
      description: val.description || undefined
    }).subscribe({
      next: (updated) => {
        this.project.set(updated);
        this.savingDetails.set(false);
        this.detailsSuccess.set(true);
        setTimeout(() => this.detailsSuccess.set(false), 3000);
      },
      error: (err) => {
        this.detailsError.set(err?.error?.detail || 'Failed to update project.');
        this.savingDetails.set(false);
      }
    });
  }

  submitInvite(): void {
    if (this.inviteEmail.invalid) {
      this.inviteEmail.markAsTouched();
      return;
    }
    this.inviting.set(true);
    this.inviteError.set(null);
    this.inviteSuccess.set(false);

    this.projectService.inviteMember(this.projectId, this.inviteEmail.value!).subscribe({
      next: () => {
        this.inviting.set(false);
        this.inviteSuccess.set(true);
        this.inviteEmail.reset();
        setTimeout(() => this.inviteSuccess.set(false), 3000);
      },
      error: (err) => {
        this.inviting.set(false);
        this.inviteError.set(err?.error?.detail || 'Failed to send invite.');
      }
    });
  }

  removeMember(userId: number): void {
    if (confirm('Are you sure you want to remove this member from the project?')) {
      this.projectService.removeMember(this.projectId, userId).subscribe({
        next: () => {
          this.members.update(ms => ms.filter(m => m.user_id !== userId));
        },
        error: (err) => {
          alert(err?.error?.detail || 'Failed to remove member');
        }
      });
    }
  }

  submitCreateLabel(): void {
    if (!this.newLabelName.trim()) {
      this.labelError.set('Label name is required');
      return;
    }
    this.creatingLabel.set(true);
    this.labelError.set(null);
    this.labelService.createLabel(this.projectId, this.newLabelName.trim(), this.newLabelColor).subscribe({
      next: (label) => {
        this.labels.update(ls => [...ls, label]);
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
    this.labelService.deleteLabel(labelId).subscribe({
      next: () => {
        this.labels.update(ls => ls.filter(l => l.id !== labelId));
      }
    });
  }

  initials(name: string): string {
    if (!name) return '?';
    return name.split(' ').map(w => w[0]).join('').toUpperCase().slice(0, 2);
  }

  goBackToBoard(): void {
    this.router.navigate(['/projects', this.projectId]);
  }
}
