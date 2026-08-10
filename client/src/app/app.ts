import { Component, inject, signal } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { Router, NavigationEnd, ActivatedRoute } from '@angular/router';
import { filter, tap } from 'rxjs/operators';
import { AuthService } from './core/services/auth.service';
import { ProjectService } from './core/services/project.service';
import { Project } from './core/models/project.model';

@Component({
  selector: 'app-root',
  templateUrl: './app.html',
  standalone: false,
  styleUrl: './app.scss',
})
export class App {
  private readonly router = inject(Router);
  private readonly route = inject(ActivatedRoute);
  readonly authService = inject(AuthService);
  private readonly projectService = inject(ProjectService);

  isAuthRoute = signal(false);
  currentProjectId = signal<string | null>(null);
  projects = signal<Project[]>([]);

  user = toSignal(this.authService.currentUser$);

  constructor() {
    this.projectService.projects$.subscribe((list) => this.projects.set(list));

    this.authService.currentUser$.subscribe(u => {
      if (u) {
        this.loadProjects();
      } else {
        this.projectService.clearProjects();
      }
    });

    this.router.events.pipe(
      filter(e => e instanceof NavigationEnd)
    ).subscribe(() => {
      this.isAuthRoute.set(
        this.router.url.startsWith('/auth') || this.router.url.startsWith('/invite')
      );

      let current = this.route.root;
      while (current.firstChild) {
        current = current.firstChild;
      }
      this.currentProjectId.set(current.snapshot.paramMap.get('id'));
    });
  }

  loadProjects(): void {
    this.projectService.refreshProjects().subscribe({
      error: () => this.projectService.clearProjects(),
    });
  }

  logout(): void { this.authService.logout(); }
}
