import { Component, inject, OnInit, signal } from '@angular/core';
import { FormBuilder, Validators } from '@angular/forms';
import { Router } from '@angular/router';
import { Project } from '../../core/models/project.model';
import { ProjectService } from '../../core/services/project.service';

@Component({
  selector: 'app-dashboard',
  standalone: false,
  templateUrl: './dashboard.component.html',
  styleUrl: './dashboard.component.scss',
})
export class DashboardComponent implements OnInit {
  private readonly projectService = inject<ProjectService>(ProjectService);
  private readonly router = inject<Router>(Router);
  private readonly fb = inject<FormBuilder>(FormBuilder);

  projects = signal<Project[]>([]);
  loading = signal(true);
  showModal = signal(false);
  creating = signal(false);
  createError = signal<string | null>(null);

  createForm = this.fb.group({
    name: ['', [Validators.required]],
    description: [''],
  });

  ngOnInit(): void {
    this.projectService.projects$.subscribe((projects) => {
      this.projects.set(projects);
    });

    this.loadProjects();
  }

  loadProjects(): void {
    this.loading.set(true);
    this.projectService.refreshProjects().subscribe({
      next: () => this.loading.set(false),
      error: () => {
        this.projectService.clearProjects();
        this.loading.set(false);
      },
    });
  }

  openModal(): void {
    this.createForm.reset();
    this.createError.set(null);
    this.showModal.set(true);
  }

  closeModal(): void {
    this.showModal.set(false);
  }

  onCreateSubmit(): void {
    if (this.createForm.invalid) {
      this.createForm.markAllAsTouched();
      return;
    }
    this.creating.set(true);
    this.createError.set(null);

    const { name, description } = this.createForm.value;
    this.projectService.createProject(name!, description ?? '').subscribe({
      next: () => {
        this.creating.set(false);
        this.closeModal();
        this.loadProjects();
      },
      error: (err: { error?: { detail?: string } }) => {
        const detail = err?.error?.detail;
        this.createError.set(
          typeof detail === 'string' ? detail : 'Failed to create project.',
        );
        this.creating.set(false);
      },
    });
  }

  goToProject(id: number): void {
    this.router.navigate(['/projects', id]);
  }
}
