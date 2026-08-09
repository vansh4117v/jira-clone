import { inject, Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { Project } from '../models/project.model';
import { Invitation } from '../models/invitation.model';
import { environment } from '../../../environments/environment';

export interface ProjectMember {
  id: number;
  project_id: number;
  user_id: number;
  role: string;
  joined_at: string;
  user: { id: number; name: string; email: string };
}

@Injectable({ providedIn: 'root' })
export class ProjectService {
  private readonly http = inject(HttpClient);
  private readonly apiUrl = environment.apiUrl;

  getProjects(): Observable<Project[]> {
    return this.http.get<Project[]>(`${this.apiUrl}/projects`);
  }

  getProject(id: number): Observable<Project> {
    return this.http.get<Project>(`${this.apiUrl}/projects/${id}`);
  }

  createProject(name: string, description: string): Observable<Project> {
    return this.http.post<Project>(`${this.apiUrl}/projects`, { name, description });
  }

  updateProject(id: number, data: { name?: string; description?: string }): Observable<Project> {
    return this.http.put<Project>(`${this.apiUrl}/projects/${id}`, data);
  }

  getMembers(projectId: number): Observable<ProjectMember[]> {
    return this.http.get<ProjectMember[]>(`${this.apiUrl}/projects/${projectId}/members`);
  }

  inviteMember(projectId: number, email: string): Observable<Invitation> {
    return this.http.post<Invitation>(`${this.apiUrl}/projects/${projectId}/invitations`, { email });
  }

  getInvitation(token: string): Observable<Invitation> {
    return this.http.get<Invitation>(`${this.apiUrl}/invitations/${token}`);
  }

  acceptInvitation(token: string): Observable<Invitation> {
    return this.http.post<Invitation>(`${this.apiUrl}/invitations/${token}/accept`, {});
  }
}
