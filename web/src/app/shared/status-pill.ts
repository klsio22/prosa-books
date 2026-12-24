import { Component, input } from '@angular/core';

export type StatusTone = 'ok' | 'info' | 'warn' | 'muted';

/** A short state in words, tinted by its meaning (spec 028). The words carry it; color only helps. */
@Component({
  selector: 'app-status',
  template: '<ng-content />',
  host: { '[attr.data-tone]': 'tone()' },
  styles: `
    @layer components {
      :host {
        display: inline-block;
        padding: 0 0.5rem;
        font-size: 0.875rem;
        white-space: nowrap;
        color: var(--muted);
        border: 1px solid currentColor;
        border-radius: 999px;
      }

      :host([data-tone='ok']) {
        color: var(--ok);
      }

      :host([data-tone='info']) {
        color: var(--info);
      }

      :host([data-tone='warn']) {
        color: var(--warn);
      }
    }
  `,
})
export class StatusPill {
  readonly tone = input<StatusTone>('muted');
}
