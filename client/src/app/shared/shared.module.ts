import { NgModule } from '@angular/core';
import { CommonModule } from '@angular/common';
import { TaskRowComponent } from './components/task-row/task-row.component';
import { AvatarComponent } from './components/avatar/avatar.component';
import { LabelChipComponent } from './components/label-chip/label-chip.component';
import { StatusLozengeComponent } from './components/status-lozenge/status-lozenge.component';
import { AuthLayoutComponent } from './components/auth-layout/auth-layout.component';

@NgModule({
  imports: [
    CommonModule,
    TaskRowComponent,
    AvatarComponent,
    LabelChipComponent,
    StatusLozengeComponent,
    AuthLayoutComponent,
  ],
  exports: [
    CommonModule,
    TaskRowComponent,
    AvatarComponent,
    LabelChipComponent,
    StatusLozengeComponent,
    AuthLayoutComponent,
  ],
})
export class SharedModule {}
