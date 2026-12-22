import { Component, input } from '@angular/core';
import { STRINGS } from '../strings';

@Component({
  selector: 'app-job-bar',
  template: `
    <div class="bar" role="status" aria-live="polite">
      <span>{{ text.jobRunning }}: {{ label() }}</span>
      <progress max="100" [value]="progress()" [attr.aria-label]="label()"></progress>
      <span class="pct">{{ progress() }}%</span>
      <button type="button" class="btn small">{{ text.cancel }}</button>
    </div>
  `,
  styles: `
    :host {
      position: sticky;
      bottom: 0;
      display: block;
      margin-top: 2rem;
    }
    .bar {
      display: flex;
      align-items: center;
      gap: 1rem;
      padding: 0.75rem 1rem;
      background: var(--panel);
      border: 2px solid var(--fg);
      border-radius: 0.5rem;
      box-shadow: 4px 4px 0 var(--fg);
    }
    progress {
      flex: 1;
      accent-color: var(--accent);
      height: 0.75rem;
    }
    .pct {
      font-variant-numeric: tabular-nums;
    }
  `,
})
export class JobBar {
  readonly label = input.required<string>();
  readonly progress = input.required<number>();
  protected readonly text = STRINGS.mockup;
}
