export interface HistoryUser {
  id: number;
  name: string;
  email: string;
}

export interface TaskHistoryEntry {
  id: number;
  task_id: number;
  user_id: number;
  field_name: string;
  old_value: string | null;
  new_value: string | null;
  changed_at: string;
  user: HistoryUser | null;
}
