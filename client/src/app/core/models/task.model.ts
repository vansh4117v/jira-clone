export type TaskStatus = 'todo' | 'in_progress' | 'done';
export type TaskPriority = 'low' | 'medium' | 'high' | 'urgent';

export interface Label {
  id: number;
  name: string;
  color: string;
}

export interface Task {
  id: number;
  project_id: number;
  sprint_id?: number | null;
  parent_id?: number | null;
  title: string;
  description?: string | null;
  status: TaskStatus;
  priority: TaskPriority;
  assignee_id?: number | null;
  created_by: number;
  due_date?: string | null;
  created_at: string;
  updated_at: string;
  labels: Label[];
  children?: Task[];
}
