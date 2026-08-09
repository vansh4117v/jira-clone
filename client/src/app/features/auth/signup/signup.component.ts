import { Component, inject, OnInit, signal } from '@angular/core';
import { FormBuilder, Validators } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';
import { AuthService } from '../../../core/services/auth.service';
import { ProjectService } from '../../../core/services/project.service';

@Component({
  selector: 'app-signup',
  standalone: false,
  templateUrl: './signup.component.html',
  styleUrl: './signup.component.scss',
})
export class SignupComponent implements OnInit {
  private readonly fb = inject(FormBuilder);
  private readonly authService = inject(AuthService);
  private readonly projectService = inject(ProjectService);
  private readonly router = inject(Router);
  private readonly route = inject(ActivatedRoute);

  inviteEmail = signal<string | null>(null);

  form = this.fb.group({
    name: ['', [Validators.required]],
    email: ['', [Validators.required, Validators.email]],
    password: ['', [Validators.required, Validators.minLength(8)]],
  });

  loading = signal(false);
  serverError = signal<string | null>(null);

  get name() { return this.form.get('name')!; }
  get email() { return this.form.get('email')!; }
  get password() { return this.form.get('password')!; }

  ngOnInit(): void {
    const token = this.route.snapshot.queryParamMap.get('token') || this.route.snapshot.queryParamMap.get('inviteToken');
    if (token) {
      localStorage.setItem('pending_invite_token', token);
    }
    const emailParam = this.route.snapshot.queryParamMap.get('email');
    if (emailParam) {
      this.inviteEmail.set(emailParam);
      this.form.get('email')!.setValue(emailParam);
    }
  }

  onSubmit(): void {
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }
    this.loading.set(true);
    this.serverError.set(null);

    const { name, email, password } = this.form.value;
    this.authService.register(name!, email!, password!).subscribe({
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
          typeof detail === 'string'
            ? detail
            : Array.isArray(detail) && detail[0]?.msg
              ? detail[0].msg
              : 'Could not create account. Please try again.',
        );
        this.loading.set(false);
      },
    });
  }
}
