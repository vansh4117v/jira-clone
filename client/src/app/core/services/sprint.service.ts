import { inject, Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { Sprint, SprintCreate } from '../models/sprint.model';
import { Task } from '../models/task.model';
import { environment } from '../../../environments/environment';

@Injectable({ providedIn: 'root' })
export class SprintService {
  private readonly http = inject(HttpClient);
  private readonly api = environment.apiUrl;

  getSprints(projectId: number): Observable<Sprint[]> {
    return this.http.get<Sprint[]>(`${this.api}/projects/${projectId}/sprints`);
  }

  createSprint(projectId: number, data: SprintCreate): Observable<Sprint> {
    return this.http.post<Sprint>(`${this.api}/projects/${projectId}/sprints`, data);
  }

  startSprint(sprintId: number): Observable<Sprint> {
    return this.http.post<Sprint>(`${this.api}/sprints/${sprintId}/start`, {});
  }

  completeSprint(sprintId: number): Observable<Sprint> {
    return this.http.post<Sprint>(`${this.api}/sprints/${sprintId}/complete`, {});
  }

  deleteSprint(sprintId: number): Observable<Sprint> {
    return this.http.delete<Sprint>(`${this.api}/sprints/${sprintId}`);
  }

  getBacklog(projectId: number): Observable<Task[]> {
    return this.http.get<Task[]>(`${this.api}/projects/${projectId}/backlog`);
  }

  moveTaskToSprint(taskId: number, sprintId: number | null): Observable<Task> {
    return this.http.patch<Task>(`${this.api}/tasks/${taskId}/sprint`, { sprint_id: sprintId });
  }

  getActiveSprint(projectId: number): Observable<Sprint[]> {
    return this.http.get<Sprint[]>(`${this.api}/projects/${projectId}/sprints`);
  }
}
