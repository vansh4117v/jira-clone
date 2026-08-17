import { Component, EventEmitter, Input, Output } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MatIconModule } from '@angular/material/icon';
import { Task } from '../../../core/models/task.model';
import { ProjectMember } from '../../../core/services/project.service';
import { AvatarComponent } from '../avatar/avatar.component';
import { LabelChipComponent } from '../label-chip/label-chip.component';
import { StatusLozengeComponent } from '../status-lozenge/status-lozenge.component';

@Component({
  selector: 'app-task-row',
  standalone: true,
  imports: [CommonModule, MatIconModule, AvatarComponent, LabelChipComponent, StatusLozengeComponent],
  templateUrl: './task-row.component.html',
  styleUrl: './task-row.component.scss'
})
export class TaskRowComponent {
  @Input({ required: true }) task!: Task;
  @Input() isSubtask = false;
  @Input() members: ProjectMember[] = [];

  @Output() statusChange = new EventEmitter<{ task: Task; status: string }>();
  @Output() taskClick = new EventEmitter<number>();

  onRowClick(): void {
    this.taskClick.emit(this.task.id);
  }

  onStatusChange(newStatus: string): void {
    this.statusChange.emit({ task: this.task, status: newStatus });
  }

  memberName(id: number | null | undefined): string {
    if (!id) return '';
    return this.members.find(m => m.user_id === id)?.user.name ?? '';
  }
}
