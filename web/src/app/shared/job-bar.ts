import { Component, input, output } from '@angular/core';
import { Job } from '../core/jobs.service';
import { STRINGS } from '../strings';

@Component({
  selector: 'app-job-bar',
  template: `
    <div class="bar" role="status" aria-live="polite">
      <span class="label">
        <strong>{{ job().kind === 'check' ? text.checking : text.narrating }}</strong>
        {{ job().message }}
      </span>
      <progress max="100" [value]="job().progress" [attr.aria-label]="text.progress"></progress>
      <span class="pct">{{ job().progress }}%</span>
      <button type="button" class="btn small" [disabled]="job().cancelRequested" (click)="cancel.emit(job().id)">
        {{ job().cancelRequested ? text.cancelling : text.cancel }}
      </button>
    </div>
  `,
  styles: `
    :host {
      position: sticky;
      bottom: 0.75rem;
      display: block;
      margin-top: 1.5rem;
      z-index: 5;
    }
    .bar {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 0.75rem 1rem;
      padding: 0.75rem 1rem;
      background: var(--panel);
      border: 2px solid var(--fg);
      border-radius: 0.5rem;
      box-shadow: 4px 4px 0 var(--fg);
    }
    .label {
      min-width: 14rem;
    }
    progress {
      flex: 1;
      min-width: 8rem;
      height: 0.75rem;
      accent-color: var(--accent);
    }
    .pct {
      font-variant-numeric: tabular-nums;
    }
  `,
})
export class JobBar {
  readonly job = input.required<Job>();
  readonly cancel = output<number>();
  protected readonly text = STRINGS.jobs;
}
