import { Component, booleanAttribute, input, output } from '@angular/core';

export type ChoiceValue = string | number | boolean;

export interface ChoiceOption<T extends ChoiceValue> {
  readonly value: T;
  readonly label: string;
}

let nextGroup = 0;

/**
 * One choice out of a few (spec 028): a <fieldset> with real radio inputs drawn as pill buttons,
 * so arrow keys, the group name and the checked state come from the browser.
 *
 *   <app-choice-group label="Fonte" [options]="fonts" [value]="font()" (chosen)="setFont($event)" />
 */
@Component({
  selector: 'app-choice-group',
  template: `
    <fieldset class="group" [class.boxed]="boxed()">
      <legend [class.sr-only]="hideLabel()">{{ label() }}</legend>
      <div class="options">
        @for (o of options(); track o.value) {
          <label class="option">
            <input
              type="radio"
              [name]="name"
              [checked]="o.value === value()"
              (change)="chosen.emit(o.value)"
            />
            <span>{{ o.label }}</span>
          </label>
        }
      </div>
    </fieldset>
  `,
  styles: `
    @layer components {
      :host {
        display: block;
      }
      .group {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 0.5rem;
        min-width: 0;
        margin: 0;
        padding: 0;
        border: 0;
      }
      legend {
        float: left; /* a normal flex item, not drawn on the border */
        flex: var(--choice-label-flex, 0 0 auto);
        min-width: var(--choice-label-width, 0);
        padding: 0;
      }
      .options {
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
      }
      .option {
        position: relative;
        display: inline-flex;
        align-items: center;
        min-height: 2.25rem;
        padding: 0 0.875rem;
        font-size: 0.875rem;
        font-weight: 600;
        color: var(--fg);
        background: var(--panel);
        border: 1px solid var(--muted);
        border-radius: 999px;
        cursor: pointer;
        transition: background-color 0.15s ease;
      }
      .option:hover {
        background: var(--accent-soft);
      }
      .option:has(input:checked) {
        color: var(--accent-fg);
        background: var(--accent);
        border-color: var(--accent);
      }
      .option:has(input:focus-visible) {
        outline: 3px solid var(--accent);
        outline-offset: 2px;
      }
      input {
        position: absolute;
        inset: 0;
        margin: 0;
        opacity: 0;
        cursor: pointer;
      }
      /* Boxed: the options joined in one segmented box (the theme choice). */
      .boxed .options {
        gap: 0;
        border: 1px solid var(--muted);
        border-radius: 999px;
        overflow: hidden;
      }
      .boxed .option {
        border: 0;
        border-radius: 0;
      }
      .boxed .option + .option {
        border-left: 1px solid var(--muted);
      }
      .boxed .option:has(input:focus-visible) {
        outline-offset: -3px;
      }
      @media (prefers-reduced-motion: reduce) {
        .option {
          transition: none;
        }
      }
    }
  `,
})
export class ChoiceGroup<T extends ChoiceValue> {
  readonly label = input.required<string>();
  readonly options = input.required<readonly ChoiceOption<T>[]>();
  readonly value = input.required<T>();
  /** The name stays for screen readers only. */
  readonly hideLabel = input(false, { transform: booleanAttribute });
  readonly boxed = input(false, { transform: booleanAttribute });
  readonly chosen = output<T>();

  protected readonly name = `choice-${nextGroup++}`;
}
