import { Component, inject, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ActivatedRoute, Router, RouterModule } from '@angular/router';
import { ProjectService } from '../../core/services/project.service';
import { AuthService } from '../../core/services/auth.service';
import { Invitation } from '../../core/models/invitation.model';
import { AuthLayoutComponent } from '../../shared/components/auth-layout/auth-layout.component';

@Component({
  selector: 'app-invite',
  standalone: true,
  imports: [CommonModule, RouterModule, AuthLayoutComponent],
  templateUrl: './invite.component.html',
  styleUrl: './invite.component.scss'
})
export class InviteComponent implements OnInit {
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly projectService = inject(ProjectService);
  private readonly authService = inject(AuthService);

  token = signal<string>('');
  invitation = signal<Invitation | null>(null);
  loading = signal(true);
  error = signal<string | null>(null);
  accepting = signal(false);

  isLoggedIn = signal(false);

  ngOnInit(): void {
    this.isLoggedIn.set(this.authService.isLoggedIn());
    const token = this.route.snapshot.paramMap.get('token');
    if (!token) {
      this.error.set('Invalid invitation link');
      this.loading.set(false);
      return;
    }
    this.token.set(token);
    this.projectService.getInvitation(token).subscribe({
      next: (inv) => {
        this.invitation.set(inv);
        this.loading.set(false);
      },
      error: () => {
        this.error.set('Invitation not found or expired.');
        this.loading.set(false);
      }
    });
  }

  saveTokenAndRedirect(path: 'login' | 'signup'): void {
    localStorage.setItem('pending_invite_token', this.token());
    const email = this.invitation()?.email;
    this.router.navigate([`/auth/${path}`], { queryParams: { email } });
  }

  acceptInvite(): void {
    this.accepting.set(true);
    this.projectService.acceptInvitation(this.token()).subscribe({
      next: (inv) => {
        this.accepting.set(false);
        this.router.navigate(['/projects', inv.project_id]);
      },
      error: (err) => {
        this.accepting.set(false);
        this.error.set(err.error?.detail || 'Failed to accept invitation.');
      }
    });
  }
}
