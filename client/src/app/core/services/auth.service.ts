import { inject, Injectable } from '@angular/core';
import { Router } from '@angular/router';
import { BehaviorSubject, Observable, tap } from 'rxjs';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { User } from '../models/user.model';
import { environment } from '../../../environments/environment';

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly http = inject(HttpClient);
  private readonly router = inject(Router);

  private readonly apiUrl = environment.apiUrl;

  // null = not logged in, User = logged in
  private _currentUser$ = new BehaviorSubject<User | null>(null);
  readonly currentUser$ = this._currentUser$.asObservable();

  // false until /auth/me settles; guard waits on this
  private _initialized$ = new BehaviorSubject<boolean>(false);
  readonly initialized$ = this._initialized$.asObservable();

  get currentUserValue(): User | null {
    return this._currentUser$.value;
  }

  constructor() {
    // Cookie sent automatically by interceptor — just fetch user on startup.
    this.http.get<User>(`${this.apiUrl}/auth/me`).subscribe({
      next: (user) => { this._currentUser$.next(user); this._initialized$.next(true); },
      error: ()     => { this._initialized$.next(true); },
    });
  }

  login(email: string, password: string): Observable<User> {
    const body = new URLSearchParams();
    body.set('username', email);
    body.set('password', password);
    return this.http
      .post<User>(`${this.apiUrl}/auth/login`, body.toString(), {
        headers: new HttpHeaders({ 'Content-Type': 'application/x-www-form-urlencoded' }),
      })
      .pipe(tap((user) => this._currentUser$.next(user)));
  }

  register(name: string, email: string, password: string): Observable<User> {
    return this.http
      .post<User>(`${this.apiUrl}/auth/register`, { name, email, password })
      .pipe(tap((user) => this._currentUser$.next(user)));
  }

  logout(): void {
    this.http.post(`${this.apiUrl}/auth/logout`, {}).subscribe({
      complete: () => {
        this._currentUser$.next(null);
        this.router.navigate(['/auth/login']);
      },
    });
  }

  isLoggedIn(): boolean {
    return !!this._currentUser$.value;
  }
}


