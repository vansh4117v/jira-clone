import { inject, Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { Label, Task } from '../models/task.model';
import { environment } from '../../../environments/environment';

@Injectable({ providedIn: 'root' })
export class LabelService {
  private readonly http = inject(HttpClient);
  private readonly apiUrl = environment.apiUrl;

  getLabels(projectId: number): Observable<Label[]> {
    return this.http.get<Label[]>(`${this.apiUrl}/projects/${projectId}/labels`);
  }

  createLabel(projectId: number, name: string, color: string): Observable<Label> {
    return this.http.post<Label>(`${this.apiUrl}/projects/${projectId}/labels`, { name, color });
  }

  deleteLabel(labelId: number): Observable<Label> {
    return this.http.delete<Label>(`${this.apiUrl}/labels/${labelId}`);
  }

  attachLabel(taskId: number, labelId: number): Observable<Task> {
    return this.http.post<Task>(`${this.apiUrl}/tasks/${taskId}/labels/${labelId}`, {});
  }

  detachLabel(taskId: number, labelId: number): Observable<Task> {
    return this.http.delete<Task>(`${this.apiUrl}/tasks/${taskId}/labels/${labelId}`);
  }
}
