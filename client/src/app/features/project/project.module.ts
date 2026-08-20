import { NgModule } from '@angular/core';
import { CommonModule, TitleCasePipe } from '@angular/common';
import { FormsModule, ReactiveFormsModule } from '@angular/forms';
import { RouterModule, Routes } from '@angular/router';
import { DragDropModule } from '@angular/cdk/drag-drop';
import { MatIconModule } from '@angular/material/icon';
import { MatSnackBarModule } from '@angular/material/snack-bar';
import { MatTooltipModule } from '@angular/material/tooltip';
import { ProjectDetailComponent } from './components/project-detail/project-detail.component';
import { TaskDetailComponent } from './components/task-detail/task-detail.component';
import { ProjectSettingsComponent } from './components/project-settings/project-settings.component';
import { BacklogComponent } from './components/backlog/backlog.component';
import { KanbanBoardComponent } from './components/kanban-board/kanban-board.component';
import { TaskService } from '../../core/services/task.service';

import { SharedModule } from '../../shared/shared.module';

const routes: Routes = [
  { path: ':id', component: ProjectDetailComponent },
  { path: ':id/backlog', component: BacklogComponent },
  { path: ':id/settings', component: ProjectSettingsComponent },
  { path: ':id/tasks/:taskId', component: TaskDetailComponent },
];

@NgModule({
  declarations: [
    ProjectDetailComponent,
    TaskDetailComponent,
    ProjectSettingsComponent,
    KanbanBoardComponent,
    BacklogComponent,
  ],
  imports: [
    CommonModule,
    FormsModule,
    ReactiveFormsModule,
    DragDropModule,
    MatIconModule,
    MatSnackBarModule,
    MatTooltipModule,
    SharedModule,
    RouterModule.forChild(routes),
  ],
  providers: [TaskService, TitleCasePipe],
})
export class ProjectModule { }
