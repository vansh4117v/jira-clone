import { Component, inject, signal, OnInit } from '@angular/core';
import { FormBuilder, Validators } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';
import { AuthService } from '../../../core/services/auth.service';
import { ProjectService } from '../../../core/services/project.service';

@Component({
  selector: 'app-login',
  standalone: false,
  templateUrl: './login.component.html',
  styleUrl: './login.component.scss',
})
export class LoginComponent implements OnInit {
  private readonly fb = inject(FormBuilder);
  private readonly authService = inject(AuthService);
  private readonly projectService = inject(ProjectService);
  private readonly router = inject(Router);
  private readonly route = inject(ActivatedRoute);

  form = this.fb.group({
    email: ['', [Validators.required, Validators.email]],
    password: ['', [Validators.required, Validators.minLength(6)]],
  });

  loading = signal(false);
  serverError = signal<string | null>(null);
  inviteNotice = signal<string | null>(null);

  get email() { return this.form.get('email')!; }
  get password() { return this.form.get('password')!; }

  ngOnInit(): void {
    const token = this.route.snapshot.queryParamMap.get('token') || this.route.snapshot.queryParamMap.get('inviteToken');
    if (token) {
      this.router.navigate(['/invite', token]);
      return;
    }

    const email = this.route.snapshot.queryParamMap.get('email');
    if (email) {
      this.form.patchValue({ email });
    }

    const storedToken = localStorage.getItem('pending_invite_token');
    if (this.authService.isLoggedIn() && storedToken) {
      this.loading.set(true);
      this.projectService.acceptInvitation(storedToken).subscribe({
        next: (inv) => {
          localStorage.removeItem('pending_invite_token');
          this.router.navigate(['/projects', inv.project_id]);
        },
        error: (err) => {
          this.loading.set(false);
          const detail = err?.error?.detail;
          if (email && email !== this.authService.currentUserValue?.email) {
            this.authService.logout();
            this.inviteNotice.set(`This invitation was sent to ${email}. Please log in or sign up with ${email} to accept.`);
          } else {
            this.inviteNotice.set(typeof detail === 'string' ? detail : 'Failed to accept invitation.');
          }
        }
      });
    }
  }

  onSubmit(): void {
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }
    this.loading.set(true);
    this.serverError.set(null);

    const { email, password } = this.form.value;
    this.authService.login(email!, password!).subscribe({
      next: () => {
        const token = localStorage.getItem('pending_invite_token');
        if (token) {
          this.projectService.acceptInvitation(token).subscribe({
            next: (inv) => {
              localStorage.removeItem('pending_invite_token');
              this.router.navigate(['/projects', inv.project_id]);
            },
            error: () => {
              localStorage.removeItem('pending_invite_token');
              this.router.navigate(['/dashboard']);
            }
          });
        } else {
          this.router.navigate(['/dashboard']);
        }
      },
      error: (err) => {
        const detail = err?.error?.detail;
        this.serverError.set(
          typeof detail === 'string' ? detail : 'Incorrect email or password',
        );
        this.loading.set(false);
      },
    });
  }
}
