import { inject, Injectable } from '@angular/core';
import { Router } from '@angular/router';
import { BehaviorSubject, Observable, switchMap, tap } from 'rxjs';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { User } from '../models/user.model';
import { environment } from '../../../environments/environment';

interface Token {
  access_token: string;
  token_type: string;
}

interface AuthResponse {
  token: Token;
  user: User;
}

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly http = inject(HttpClient);
  private readonly router = inject(Router);

  private readonly TOKEN_KEY = 'jira_token';
  private readonly apiUrl = environment.apiUrl;

  private _currentUser$ = new BehaviorSubject<User | null>(null);
  readonly currentUser$ = this._currentUser$.asObservable();

  get currentUserValue(): User | null {
    return this._currentUser$.value;
  }

  constructor() {
    this.fetchCurrentUser();
  }

  fetchCurrentUser(): void {
    const token = this.getToken();
    if (token) {
      this.http.get<User>(`${this.apiUrl}/auth/me`).subscribe({
        next: (user) => this._currentUser$.next(user),
        error: (err) => {
          if (err?.status === 401) {
            this.logout();
          }
        },
      });
    }
  }

  private storeSession(token: string, user: User): void {
    localStorage.setItem(this.TOKEN_KEY, token);
    this._currentUser$.next(user);
  }

  login(email: string, password: string): Observable<User> {
    const body = new URLSearchParams();
    body.set('username', email);
    body.set('password', password);

    return this.http
      .post<Token>(`${this.apiUrl}/auth/login`, body.toString(), {
        headers: new HttpHeaders({ 'Content-Type': 'application/x-www-form-urlencoded' }),
      })
      .pipe(
        tap((token) => localStorage.setItem(this.TOKEN_KEY, token.access_token)),
        switchMap(() => this.http.get<User>(`${this.apiUrl}/auth/me`)),
        tap((user) => this.storeSession(localStorage.getItem(this.TOKEN_KEY)!, user)),
      );
  }

  register(name: string, email: string, password: string): Observable<AuthResponse> {
    return this.http
      .post<AuthResponse>(`${this.apiUrl}/auth/register`, { name, email, password })
      .pipe(
        tap((res) => this.storeSession(res.token.access_token, res.user)),
      );
  }

  logout(): void {
    localStorage.removeItem(this.TOKEN_KEY);
    this._currentUser$.next(null);
    this.router.navigate(['/auth/login']);
  }

  isLoggedIn(): boolean {
    return !!this.getToken();
  }

  getToken(): string | null {
    return localStorage.getItem(this.TOKEN_KEY);
  }
}
