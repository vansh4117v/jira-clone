export type NotificationType = 'system' | 'due_reminder' | 'comment' | 'assignment' | 'update';

export interface Notification {
  id: number;
  user_id: number;
  task_id: number;
  task_title: string | null;
  project_id: number | null;
  type: NotificationType;
  message: string;
  is_read: boolean;
  created_at: string;
}
