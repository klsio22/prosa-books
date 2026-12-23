import { Component, booleanAttribute, input } from '@angular/core';
import { RouterLink } from '@angular/router';
import { Button } from './button';

/**
 * The way back (spec 028): the shared button with a drawn arrow and its words.
 * compact: on narrow screens only the arrow shows; the words stay as the link's name for screen readers.
 */
@Component({
  selector: 'app-back-link',
  imports: [RouterLink, Button],
  template: `
    <a appButton [routerLink]="to()" [class.compact]="compact()">
      <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true">
        <path
          d="M15 5l-7 7 7 7"
          fill="none"
          stroke="currentColor"
          stroke-width="2.4"
          stroke-linecap="round"
          stroke-linejoin="round"
        />
      </svg>
      <span class="label">{{ label() }}</span>
    </a>
  `,
  styles: `
    :host {
      display: inline-flex;
    }
    a {
      gap: 0.35rem;
      padding-inline: 0.6rem 1rem;
    }
    @media (max-width: 40rem) {
      .compact {
        min-width: 2.75rem;
        padding: 0;
      }
      .compact .label {
        position: absolute;
        width: 1px;
        height: 1px;
        overflow: hidden;
        clip-path: inset(50%);
        white-space: nowrap;
      }
    }
  `,
})
export class BackLink {
  readonly to = input<string | readonly unknown[]>('/');
  readonly label = input.required<string>();
  readonly compact = input(false, { transform: booleanAttribute });
}
