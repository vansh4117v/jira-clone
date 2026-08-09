import { Component, EventEmitter, Input, Output } from '@angular/core';
import { CommonModule } from '@angular/common';

@Component({
  selector: 'app-status-lozenge',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './status-lozenge.component.html',
  styleUrl: './status-lozenge.component.scss'
})
export class StatusLozengeComponent {
  @Input({ required: true }) status!: string;
  @Input() interactive = true;

  @Output() statusChange = new EventEmitter<string>();

  onSelectChange(event: Event): void {
    event.stopPropagation();
    const target = event.target as HTMLSelectElement;
    if (target.value && target.value !== this.status) {
      this.statusChange.emit(target.value);
    }
  }

  onSelectClick(event: Event): void {
    event.stopPropagation();
  }
}
