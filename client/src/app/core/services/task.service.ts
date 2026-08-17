import { inject, Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
import { Task } from '../models/task.model';
import { environment } from '../../../environments/environment';

export interface TaskFilters {
  status?: string;
  priority?: string;
  assignee_id?: number;
  include_subtasks?: boolean;
}

export interface TaskCreateData {
  title: string;
  description?: string;
  priority?: string;
  assignee_id?: number | null;
  due_date?: string | null;
  parent_id?: number | null;
  status?: string;
}

export interface TaskWithSubtasks extends Task {
  children: Task[];
}

@Injectable({ providedIn: 'root' })
export class TaskService {
  private readonly http = inject(HttpClient);
  private readonly api = environment.apiUrl;

  getTasks(projectId: number, filters: TaskFilters = {}): Observable<Task[]> {
    let params = new HttpParams();
    if (filters.status)      params = params.set('status',      filters.status);
    if (filters.priority)    params = params.set('priority',    filters.priority);
    if (filters.assignee_id) params = params.set('assignee_id', filters.assignee_id);
    if (filters.include_subtasks) params = params.set('include_subtasks', 'true');
    return this.http.get<Task[]>(`${this.api}/projects/${projectId}/tasks`, { params });
  }

  getTask(taskId: number): Observable<TaskWithSubtasks> {
    return this.http.get<TaskWithSubtasks>(`${this.api}/tasks/${taskId}`);
  }

  createTask(projectId: number, data: TaskCreateData): Observable<Task> {
    return this.http.post<Task>(`${this.api}/projects/${projectId}/tasks`, data);
  }

  updateTask(taskId: number, data: Partial<TaskCreateData>): Observable<Task> {
    return this.http.patch<Task>(`${this.api}/tasks/${taskId}`, data);
  }

  deleteTask(taskId: number): Observable<Task> {
    return this.http.delete<Task>(`${this.api}/tasks/${taskId}`);
  }

  getSubtasks(taskId: number): Observable<Task[]> {
    return this.http.get<Task[]>(`${this.api}/tasks/${taskId}/subtasks`);
  }

  searchTasks(projectId: number, q: string): Observable<Task[]> {
    const params = new HttpParams().set('q', q);
    return this.http.get<Task[]>(`${this.api}/projects/${projectId}/search`, { params });
  }
}
