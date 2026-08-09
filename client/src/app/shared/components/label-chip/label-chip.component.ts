import { Component, EventEmitter, Input, Output } from '@angular/core';
import { CommonModule } from '@angular/common';

@Component({
  selector: 'app-label-chip',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './label-chip.component.html',
  styleUrl: './label-chip.component.scss'
})
export class LabelChipComponent {
  @Input({ required: true }) name!: string;
  @Input() color = '#4C9AFF';
  @Input() removable = false;

  @Output() remove = new EventEmitter<void>();

  onRemoveClick(event: Event): void {
    event.stopPropagation();
    this.remove.emit();
  }
}
