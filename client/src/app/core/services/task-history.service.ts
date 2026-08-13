import { inject, Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { TaskHistoryEntry } from '../models/task-history.model';
import { environment } from '../../../environments/environment';

@Injectable({ providedIn: 'root' })
export class TaskHistoryService {
  private readonly http = inject(HttpClient);
  private readonly api = environment.apiUrl;

  getHistory(taskId: number): Observable<TaskHistoryEntry[]> {
    return this.http.get<TaskHistoryEntry[]>(`${this.api}/tasks/${taskId}/history`);
  }
}
