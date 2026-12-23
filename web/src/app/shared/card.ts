import { Component } from '@angular/core';

/** The soft box that groups one subject of a page (spec 028): <section appCard aria-labelledby="...">. */
@Component({
  selector: '[appCard]',
  template: '<ng-content />',
  styles: `
    @layer components {
      :host {
        display: block;
        padding: clamp(0.9rem, 1.5vw, 1.5rem);
        background: var(--panel);
        border: 1px solid var(--line);
        border-radius: 0.75rem;
        box-shadow:
          0 1px 2px rgb(0 0 0 / 0.08),
          0 10px 28px rgb(0 0 0 / 0.08);
      }
    }
  `,
})
export class Card {}
