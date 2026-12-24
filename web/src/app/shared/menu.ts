import { Component, input } from '@angular/core';

/**
 * A small menu window over the page (spec 028), on a native popover, so Escape, a click outside and
 * popovertarget work by themselves. It grows from the corner it hangs on and fades back on close.
 *
 *   <button type="button" appButton popovertarget="aa-menu">Aa</button>
 *   <dialog id="aa-menu" popover appMenu aria-label="Leitura">...</dialog>
 *
 * from="top" hangs under a top bar, from="bottom" stands on a dock. The page moves it with
 * --menu-top, --menu-bottom and --menu-width. Styles are in the "components" layer: page CSS wins.
 */
@Component({
  selector: '[appMenu]',
  template: '<ng-content />',
  host: { '[attr.data-from]': 'from()' },
  styles: `
    @layer components {
      :host {
        position: fixed;
        inset: var(--menu-top, 4.125rem) 1rem auto auto;
        box-sizing: border-box;
        width: min(var(--menu-width, 23rem), calc(100vw - 2rem));
        max-height: calc(100dvh - var(--menu-top, 4.125rem) - 1.5rem);
        overflow: auto;
        margin: 0;
        padding: 1rem 1.25rem;
        color: var(--fg);
        background: var(--panel);
        border: 1px solid var(--line);
        border-radius: 0.75rem;
        box-shadow: 0 12px 32px rgb(0 0 0 / 0.18);
        opacity: 0;
        transform: translateY(-0.5rem) scale(0.95);
        transform-origin: top right;
        transition:
          opacity 0.16s ease-in,
          transform 0.16s ease-in,
          overlay 0.16s allow-discrete,
          display 0.16s allow-discrete;
      }

      :host([data-from='bottom']) {
        inset: auto 1rem var(--menu-bottom, 5rem) auto;
        transform: translateY(0.5rem) scale(0.95);
        transform-origin: bottom right;
      }

      :host(:popover-open) {
        opacity: 1;
        transform: none;
        transition-duration: 0.24s;
        transition-timing-function: cubic-bezier(0.2, 0.9, 0.3, 1);
      }

      @starting-style {
        :host(:popover-open) {
          opacity: 0;
          transform: translateY(-0.5rem) scale(0.95);
        }

        :host([data-from='bottom']:popover-open) {
          transform: translateY(0.5rem) scale(0.95);
        }
      }

      /* Only a short fade: nothing grows or slides. */
      @media (prefers-reduced-motion: reduce) {
        :host {
          transform: none !important;
          transition-duration: 0.12s !important;
        }
      }
    }
  `,
})
export class Menu {
  readonly from = input<'top' | 'bottom'>('top');
}
