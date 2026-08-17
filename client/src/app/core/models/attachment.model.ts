export interface Attachment {
  id: number;
  task_id: number;
  uploaded_by: number;
  file_name: string;
  file_url: string;  // presigned GET URL — fresh on each list fetch
  file_size: number;
  file_type: string;
  created_at: string;
}

export interface PresignedUrlResponse {
  upload_url: string;
  file_key: string;
}
