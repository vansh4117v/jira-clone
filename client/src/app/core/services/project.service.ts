import { inject, Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { BehaviorSubject, Observable, tap } from 'rxjs';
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
  private readonly projectsSubject = new BehaviorSubject<Project[]>([]);

  readonly projects$ = this.projectsSubject.asObservable();

  getProjects(): Observable<Project[]> {
    return this.http.get<Project[]>(`${this.apiUrl}/projects`).pipe(
      tap((projects) => this.projectsSubject.next(projects))
    );
  }

  refreshProjects(): Observable<Project[]> {
    return this.getProjects();
  }

  clearProjects(): void {
    this.projectsSubject.next([]);
  }

  getProject(id: number): Observable<Project> {
    return this.http.get<Project>(`${this.apiUrl}/projects/${id}`);
  }

  createProject(name: string, description: string): Observable<Project> {
    return this.http.post<Project>(`${this.apiUrl}/projects`, { name, description }).pipe(
      tap((project) => {
        const current = this.projectsSubject.value;
        this.projectsSubject.next([project, ...current]);
      })
    );
  }

  updateProject(id: number, data: { name?: string; description?: string }): Observable<Project> {
    return this.http.put<Project>(`${this.apiUrl}/projects/${id}`, data);
  }

  getMembers(projectId: number): Observable<ProjectMember[]> {
    return this.http.get<ProjectMember[]>(`${this.apiUrl}/projects/${projectId}/members`);
  }

  removeMember(projectId: number, userId: number): Observable<ProjectMember> {
    return this.http.delete<ProjectMember>(`${this.apiUrl}/projects/${projectId}/members/${userId}`);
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
