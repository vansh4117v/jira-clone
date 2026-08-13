import { inject, Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { Comment } from '../models/comment.model';
import { environment } from '../../../environments/environment';

@Injectable({ providedIn: 'root' })
export class CommentService {
  private readonly http = inject(HttpClient);
  private readonly api = environment.apiUrl;

  getComments(taskId: number): Observable<Comment[]> {
    return this.http.get<Comment[]>(`${this.api}/tasks/${taskId}/comments`);
  }

  createComment(taskId: number, content: string): Observable<Comment> {
    return this.http.post<Comment>(`${this.api}/tasks/${taskId}/comments`, { content });
  }

  deleteComment(taskId: number, commentId: number): Observable<Comment> {
    return this.http.delete<Comment>(`${this.api}/tasks/${taskId}/comments/${commentId}`);
  }
}
