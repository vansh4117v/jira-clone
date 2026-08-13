import { Task } from './task.model';

export type SprintStatus = 'planned' | 'active' | 'completed';

export interface Sprint {
  id: number;
  project_id: number;
  name: string;
  goal: string | null;
  start_date: string;
  end_date: string;
  status: SprintStatus;
  task_count: number;
  created_at: string;
}

export interface SprintDetail extends Sprint {
  tasks: Task[];
}

export interface SprintCreate {
  name: string;
  goal?: string;
  start_date: string;
  end_date: string;
}
