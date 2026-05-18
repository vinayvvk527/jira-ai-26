import { CommonModule } from '@angular/common';
import { Component, EventEmitter, Input, Output } from '@angular/core';
import { MatIconModule } from '@angular/material/icon';
import { Breakdown, Bug, Story, Task } from '../../models/work-item.model';
import { WorkItemCardComponent, WorkItemKind } from '../work-item-card/work-item-card.component';

export interface ItemChange {
  kind: WorkItemKind;
  item: Story | Task | Bug;
}

@Component({
  selector: 'app-work-item-board',
  standalone: true,
  imports: [CommonModule, MatIconModule, WorkItemCardComponent],
  templateUrl: './work-item-board.component.html',
  styleUrls: ['./work-item-board.component.scss'],
})
export class WorkItemBoardComponent {
  @Input({ required: true }) breakdown!: Breakdown;
  @Output() itemChange = new EventEmitter<ItemChange>();

  onChange(kind: WorkItemKind, item: Story | Task | Bug): void {
    this.itemChange.emit({ kind, item });
  }
}
