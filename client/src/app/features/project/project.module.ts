import { NgModule } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule, ReactiveFormsModule } from '@angular/forms';
import { RouterModule, Routes } from '@angular/router';
import { DragDropModule } from '@angular/cdk/drag-drop';
import { ProjectDetailComponent } from './project-detail.component';
import { TaskDetailComponent } from './task-detail.component';
import { ProjectSettingsComponent } from './project-settings.component';
import { KanbanBoardComponent } from './components/kanban-board/kanban-board.component';
import { ProjectService } from '../../core/services/project.service';
import { TaskService } from '../../core/services/task.service';

import { SharedModule } from '../../shared/shared.module';

const routes: Routes = [
  { path: ':id',               component: ProjectDetailComponent },
  { path: ':id/settings',      component: ProjectSettingsComponent },
  { path: ':id/tasks/:taskId', component: TaskDetailComponent   },
];

@NgModule({
  declarations: [
    ProjectDetailComponent,
    TaskDetailComponent,
    ProjectSettingsComponent,
    KanbanBoardComponent,
  ],
  imports: [
    CommonModule,
    FormsModule,
    ReactiveFormsModule,
    DragDropModule,
    SharedModule,
    RouterModule.forChild(routes),
  ],
  providers: [ProjectService, TaskService],
})
export class ProjectModule {}
