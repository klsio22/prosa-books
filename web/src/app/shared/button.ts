import { Component, booleanAttribute, input } from '@angular/core';

export type ButtonVariant = 'primary' | 'secondary' | 'danger' | 'danger-outline' | 'ghost';
export type ButtonSize = 'sm' | 'md' | 'lg';

/**
 * The one button of the app (spec 028). It sits on a native <button> or <a>, so the element keeps
 * everything it does by itself: disabled, type, routerLink, href, download, popovertarget, keyboard.
 *
 *   <button type="button" appButton variant="primary" (click)="save()">Salvar</button>
 *   <a appButton size="sm" [routerLink]="['/ler', slug]">Ler</a>
 *   <button type="button" appButton variant="ghost" icon aria-label="Fechar">✕</button>
 *
 * A button with aria-pressed="true" or aria-checked="true" looks chosen (filled with the accent).
 * Styles are in the "components" cascade layer: a page places or tints a button with its own classes,
 * or with --btn-fg, --btn-bg, --btn-border and --btn-hover, and always wins.
 */
@Component({
  selector: 'button[appButton], a[appButton]',
  template: '<ng-content />',
  host: {
    class: 'app-btn',
    '[attr.data-variant]': 'variant()',
    '[attr.data-size]': 'size()',
    '[class.icon]': 'icon()',
  },
  styles: `
    @layer components {
      :host {
        --_fg: var(--btn-fg, var(--fg));
        --_bg: var(--btn-bg, var(--panel));
        --_border: var(--btn-border, var(--muted));
        display: inline-flex;
        align-items: center;
        justify-content: center;
        gap: 0.4rem;
        box-sizing: border-box;
        min-height: 2.75rem;
        padding: 0 1.125rem;
        font: inherit;
        font-size: 0.9375rem;
        font-weight: 600;
        line-height: 1.2;
        white-space: nowrap;
        color: var(--_fg);
        text-decoration: none;
        background: var(--_bg);
        border: 1px solid var(--_border);
        border-radius: 999px;
        cursor: pointer;
        transition:
          transform 0.12s ease-out,
          background-color 0.15s ease,
          box-shadow 0.15s ease,
          color 0.15s ease;
      }

      :host(:hover:not(:disabled)) {
        background: var(--btn-hover, var(--accent-soft));
      }

      :host(:active:not(:disabled)) {
        transform: scale(0.96);
      }

      :host(:disabled) {
        opacity: 0.5;
        cursor: not-allowed;
      }

      :host([data-size='sm']) {
        min-height: 2.25rem;
        padding: 0 0.875rem;
        font-size: 0.875rem;
      }

      :host([data-size='lg']) {
        min-height: 3rem;
        padding: 0 1.25rem;
        font-size: 1rem;
      }

      /* Primary, and any chosen button: filled with the accent. */
      :host([data-variant='primary']),
      :host([aria-pressed='true']),
      :host([aria-checked='true']) {
        color: var(--accent-fg);
        background: var(--accent);
        border-color: var(--accent);
      }

      :host([data-variant='primary']) {
        font-weight: 700;
        box-shadow: 0 2px 8px rgb(0 0 0 / 0.16);
      }

      :host([data-variant='primary']:hover:not(:disabled)),
      :host([aria-pressed='true']:hover:not(:disabled)),
      :host([aria-checked='true']:hover:not(:disabled)) {
        background: var(--accent);
        box-shadow: 0 4px 14px rgb(0 0 0 / 0.24);
      }

      :host([data-variant='danger']) {
        color: var(--danger-fg);
        background: var(--danger);
        border-color: var(--danger);
      }

      :host([data-variant='danger']:hover:not(:disabled)) {
        background: var(--danger);
        box-shadow: 0 4px 14px rgb(0 0 0 / 0.24);
      }

      :host([data-variant='danger-outline']) {
        color: var(--danger);
        border-color: var(--danger);
      }

      :host([data-variant='ghost']) {
        background: transparent;
        border-color: transparent;
      }

      :host([data-variant='ghost']:hover:not(:disabled)) {
        background: var(--btn-hover, var(--accent-soft));
      }

      /* Icon only: as wide as it is tall; the name goes in aria-label. */
      :host(.icon) {
        min-width: 2.75rem;
        padding: 0;
        font-size: 1.25rem;
      }

      :host(.icon[data-size='sm']) {
        min-width: 2.25rem;
        font-size: 1.125rem;
      }

      @media (prefers-reduced-motion: reduce) {
        :host {
          transition: none;
        }

        :host(:active:not(:disabled)) {
          transform: none;
        }
      }
    }
  `,
})
export class Button {
  readonly variant = input<ButtonVariant>('secondary');
  readonly size = input<ButtonSize>('md');
  /** Icon only (square): give the button an aria-label. */
  readonly icon = input(false, { transform: booleanAttribute });
}
