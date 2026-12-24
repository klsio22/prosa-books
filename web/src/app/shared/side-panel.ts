import { Component, ElementRef, inject, input } from '@angular/core';
import { STRINGS } from '../strings';
import { Button } from './button';

/**
 * A panel with a title and a close button (spec 028), like the chapters list of the reader: a native
 * popover that grows out of the button that opens it.
 *
 *   <button type="button" appButton popovertarget="chapters-panel">Capítulos</button>
 *   <aside id="chapters-panel" popover appSidePanel heading="Capítulos">...</aside>
 *
 * The page places it (inset, max-height, transform-origin at the button). Page CSS always wins.
 */
@Component({
  selector: '[appSidePanel]',
  imports: [Button],
  template: `
    <div class="head">
      <h2>{{ heading() }}</h2>
      <button type="button" appButton variant="ghost" icon [attr.aria-label]="text.close" (click)="close()">✕</button>
    </div>
    <ng-content />
  `,
  host: { '[attr.aria-label]': 'heading()' },
  styles: `
    @layer components {
      :host {
        position: fixed;
        inset: auto auto 1rem 1rem;
        box-sizing: border-box;
        width: min(24rem, calc(100vw - 2rem));
        max-height: 70dvh;
        margin: 0;
        padding: 1rem 1.25rem 1.5rem;
        overflow: auto;
        color: var(--fg);
        background: var(--panel);
        border: 1px solid var(--line);
        border-radius: 1rem;
        box-shadow:
          0 18px 48px rgb(0 0 0 / 0.28),
          0 2px 8px rgb(0 0 0 / 0.12);
        opacity: 0;
        transform: translateY(1rem) scale(0.4);
        transform-origin: bottom left;
      }

      :host::backdrop {
        background-color: rgb(0 0 0 / 0);
      }

      :host,
      :host::backdrop {
        transition:
          opacity 0.16s ease-in,
          transform 0.16s ease-in,
          background-color 0.16s ease-in,
          overlay 0.16s allow-discrete,
          display 0.16s allow-discrete;
      }

      :host(:popover-open) {
        opacity: 1;
        transform: none;
        transition-duration: 0.24s;
        /* A small overshoot, like a window popping out of the button. */
        transition-timing-function: ease-out, cubic-bezier(0.34, 1.25, 0.64, 1);
      }

      :host(:popover-open)::backdrop {
        background-color: rgb(0 0 0 / 0.15);
        transition-duration: 0.24s;
      }

      @starting-style {
        :host(:popover-open) {
          opacity: 0;
          transform: translateY(1rem) scale(0.4);
        }

        :host(:popover-open)::backdrop {
          background-color: rgb(0 0 0 / 0);
        }
      }

      .head {
        display: flex;
        align-items: center;
        justify-content: space-between;
      }

      h2 {
        margin: 0;
      }

      @media (prefers-reduced-motion: reduce) {
        :host {
          transform: none !important;
          transition-duration: 0.12s !important;
        }
      }
    }
  `,
})
export class SidePanel {
  readonly heading = input.required<string>();
  protected readonly text = STRINGS.reader;
  private readonly host = inject<ElementRef<HTMLElement>>(ElementRef);

  /** Closes the panel; the browser gives the focus back to the button that opened it. */
  close(): void {
    this.host.nativeElement.hidePopover?.();
  }
}
