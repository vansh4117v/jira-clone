import { Component, inject, signal, computed, OnDestroy } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { Router, NavigationEnd, ActivatedRoute } from '@angular/router';
import { filter } from 'rxjs/operators';
import { AuthService } from './core/services/auth.service';
import { ProjectService } from './core/services/project.service';
import { NotificationService } from './core/services/notification.service';
import { Project } from './core/models/project.model';
import { Notification } from './core/models/notification.model';

@Component({
  selector: 'app-root',
  templateUrl: './app.html',
  standalone: false,
  styleUrl: './app.scss',
})
export class App implements OnDestroy {
  private readonly router = inject(Router);
  private readonly route = inject(ActivatedRoute);
  readonly authService = inject(AuthService);
  private readonly projectService = inject(ProjectService);
  readonly notifService = inject(NotificationService);

  isAuthRoute = signal(false);
  currentProjectId = signal<string | null>(null);
  projects = signal<Project[]>([]);
  showNotifPanel = signal(false);
  notifications = signal<Notification[]>([]);

  user = toSignal(this.authService.currentUser$);
  unreadCount = this.notifService.unreadCount;

  constructor() {
    this.projectService.projects$.subscribe((list) => this.projects.set(list));

    this.authService.currentUser$.subscribe(u => {
      if (u) {
        this.loadProjects();
        this.notifService.startPolling();
      } else {
        this.projectService.clearProjects();
        this.notifService.stopPolling();
        this.notifications.set([]);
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

  toggleNotifPanel(): void {
    if (!this.showNotifPanel()) {
      this.notifService.getNotifications().subscribe({
        next: (list) => this.notifications.set(list)
      });
    }
    this.showNotifPanel.update(v => !v);
  }

  closeNotifPanel(): void {
    this.showNotifPanel.set(false);
  }

  markRead(notif: Notification): void {
    if (!notif.is_read) {
      this.notifService.markAsRead(notif.id).subscribe({
        next: (updated) => {
          this.notifications.update(list =>
            list.map(n => n.id === updated.id ? { ...n, is_read: true } : n)
          );
          this.notifService.refreshCount();
        }
      });
    }
    this.closeNotifPanel();
    if (notif.project_id && notif.task_id) {
      this.router.navigate(['/projects', notif.project_id, 'tasks', notif.task_id]);
    }
  }

  markAllRead(): void {
    this.notifService.markAllAsRead().subscribe({
      next: (list) => {
        this.notifications.set(list);
        this.notifService.refreshCount();
      }
    });
  }

  logout(): void { this.authService.logout(); }

  ngOnDestroy(): void {
    this.notifService.stopPolling();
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
}
