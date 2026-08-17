import { inject, Injectable } from '@angular/core';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Observable, switchMap, map } from 'rxjs';
import { Attachment, PresignedUrlResponse } from '../models/attachment.model';
import { environment } from '../../../environments/environment';

@Injectable({ providedIn: 'root' })
export class AttachmentService {
  private readonly http = inject(HttpClient);
  private readonly api = environment.apiUrl;

  getPresignedUrl(taskId: number, filename: string, filetype: string): Observable<PresignedUrlResponse> {
    return this.http.get<PresignedUrlResponse>(
      `${this.api}/tasks/${taskId}/attachments/presigned-url`,
      { params: { filename, filetype } }
    );
  }


  uploadToS3(uploadUrl: string, file: File): Observable<void> {
    return this.http.put(uploadUrl, file, {
      headers: new HttpHeaders({ 'Content-Type': file.type }),
      // Observe response to get void back; S3 returns 200 with empty body.
      observe: 'response',
    }).pipe(map(() => undefined));
  }

  confirmAttachment(
    taskId: number,
    fileKey: string,
    fileName: string,
    fileSize: number,
    fileType: string,
  ): Observable<Attachment> {
    return this.http.post<Attachment>(`${this.api}/tasks/${taskId}/attachments`, {
      file_key: fileKey,
      file_name: fileName,
      file_size: fileSize,
      file_type: fileType,
    });
  }

  uploadAttachment(taskId: number, file: File): Observable<Attachment> {
    return this.getPresignedUrl(taskId, file.name, file.type).pipe(
      switchMap(({ upload_url, file_key }) =>
        this.uploadToS3(upload_url, file).pipe(
          switchMap(() =>
            this.confirmAttachment(taskId, file_key, file.name, file.size, file.type)
          )
        )
      )
    );
  }

  getAttachments(taskId: number): Observable<Attachment[]> {
    return this.http.get<Attachment[]>(`${this.api}/tasks/${taskId}/attachments`);
  }

  deleteAttachment(attachmentId: number): Observable<Attachment> {
    return this.http.delete<Attachment>(`${this.api}/attachments/${attachmentId}`);
  }
}
