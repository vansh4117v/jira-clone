export interface InvitationProject {
  id: number;
  name: string;
}

export interface InvitationInviter {
  id: number;
  name: string;
}

export interface Invitation {
  id: number;
  invited_by: number;
  project_id: number;
  email: string;
  token: string;
  status: 'pending' | 'accepted' | 'expired';
  created_at: string;
  expires_at: string;
  project?: InvitationProject | null;
  invited_by_user?: InvitationInviter | null;
}
