import { CommonModule } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatMenuModule } from '@angular/material/menu';
import { MatToolbarModule } from '@angular/material/toolbar';
import { Breakdown, Bug, Story, Task } from './models/work-item.model';
import { BreakdownService } from './services/breakdown.service';
import { ExportService } from './services/export.service';
import { RequirementsFormComponent } from './components/requirements-form/requirements-form.component';
import { ItemChange, WorkItemBoardComponent } from './components/work-item-board/work-item-board.component';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [
    CommonModule,
    MatButtonModule,
    MatIconModule,
    MatMenuModule,
    MatToolbarModule,
    RequirementsFormComponent,
    WorkItemBoardComponent,
  ],
  templateUrl: './app.component.html',
  styleUrls: ['./app.component.scss'],
})
export class AppComponent {
  private breakdownService = inject(BreakdownService);
  private exportService = inject(ExportService);

  loading = false;
  errorMessage: string | null = null;
  breakdown: Breakdown | null = null;

  onSubmit(payload: { projectName: string; requirements: string; extraContext: string }): void {
    this.loading = true;
    this.errorMessage = null;
    this.breakdown = null;

    this.breakdownService
      .generate({
        project_name: payload.projectName,
        requirements: payload.requirements,
        extra_context: payload.extraContext || undefined,
      })
      .subscribe({
        next: (result) => {
          this.breakdown = result;
          this.loading = false;
        },
        error: (err: HttpErrorResponse) => {
          const detail =
            err.error && typeof err.error === 'object' && 'detail' in err.error
              ? (err.error as { detail: string }).detail
              : err.message || 'Unknown error';
          this.errorMessage = `Failed to generate breakdown: ${detail}`;
          this.loading = false;
        },
      });
  }

  onItemChange(change: ItemChange): void {
    if (!this.breakdown) return;
    const { kind, item } = change;
    if (kind === 'story') {
      this.breakdown.stories = this.replaceById(this.breakdown.stories, item as Story);
    } else if (kind === 'task') {
      this.breakdown.tasks = this.replaceById(this.breakdown.tasks, item as Task);
    } else if (kind === 'bug') {
      this.breakdown.bugs = this.replaceById(this.breakdown.bugs, item as Bug);
    }
    // Re-emit a new top-level reference so Angular picks up the change.
    this.breakdown = { ...this.breakdown };
  }

  reset(): void {
    this.breakdown = null;
    this.errorMessage = null;
  }

  exportJson(): void {
    if (this.breakdown) this.exportService.exportJson(this.breakdown);
  }

  exportMarkdown(): void {
    if (this.breakdown) this.exportService.exportMarkdown(this.breakdown);
  }

  private replaceById<T extends { id: string }>(list: T[], updated: T): T[] {
    const i = list.findIndex((x) => x.id === updated.id);
    if (i < 0) return list;
    const copy = list.slice();
    copy[i] = updated;
    return copy;
  }
}
