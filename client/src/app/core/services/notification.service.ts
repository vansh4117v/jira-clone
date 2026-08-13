import { inject, Injectable, OnDestroy, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { BehaviorSubject, interval, Observable, Subject, switchMap } from 'rxjs';
import { takeUntil } from 'rxjs/operators';
import { Notification } from '../models/notification.model';
import { environment } from '../../../environments/environment';

@Injectable({ providedIn: 'root' })
export class NotificationService implements OnDestroy {
  private readonly http = inject(HttpClient);
  private readonly api = environment.apiUrl;

  private readonly destroy$ = new Subject<void>();
  private readonly stopPoll$ = new Subject<void>();

  readonly unreadCount = signal(0);

  getNotifications(): Observable<Notification[]> {
    return this.http.get<Notification[]>(`${this.api}/notifications`);
  }

  getUnreadCount(): Observable<{ count: number }> {
    return this.http.get<{ count: number }>(`${this.api}/notifications/unread-count`);
  }

  markAsRead(id: number): Observable<Notification> {
    return this.http.patch<Notification>(`${this.api}/notifications/${id}`, {});
  }

  markAllAsRead(): Observable<Notification[]> {
    return this.http.patch<Notification[]>(`${this.api}/notifications/read-all`, {});
  }

  startPolling(): void {
    this.stopPoll$.next(); // reset any existing poll

    // Poll immediately, then every 25 seconds
    this.refreshCount();
    interval(25_000)
      .pipe(
        takeUntil(this.stopPoll$),
        takeUntil(this.destroy$),
        switchMap(() => this.getUnreadCount())
      )
      .subscribe({ next: (r) => this.unreadCount.set(r.count) });
  }

  stopPolling(): void {
    this.stopPoll$.next();
    this.unreadCount.set(0);
  }

  refreshCount(): void {
    this.getUnreadCount().subscribe({ next: (r) => this.unreadCount.set(r.count) });
  }

  ngOnDestroy(): void {
    this.destroy$.next();
    this.destroy$.complete();
  }
}
