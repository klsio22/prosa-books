import { Component, input, output } from '@angular/core';
import { Button } from './button';

/**
 * A value with a smaller and a larger step (spec 028), like "Tamanho do texto  A−  20 px  A+".
 * A <fieldset> names the pair; the value is an <output> that screen readers hear when it changes.
 */
@Component({
  selector: 'app-stepper',
  imports: [Button],
  template: `
    <fieldset class="stepper">
      <legend>{{ label() }}</legend>
      <button type="button" appButton size="sm" class="step" [disabled]="!canDown()" (click)="stepped.emit(-1)">
        {{ downText() }}<span class="sr-only">: {{ downLabel() }}</span>
      </button>
      <output aria-live="polite">{{ value() }}</output>
      <button type="button" appButton size="sm" class="step" [disabled]="!canUp()" (click)="stepped.emit(1)">
        {{ upText() }}<span class="sr-only">: {{ upLabel() }}</span>
      </button>
    </fieldset>
  `,
  styles: `
    @layer components {
      :host {
        display: block;
      }
      .stepper {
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
        flex: var(--stepper-label-flex, 0 0 auto);
        min-width: var(--stepper-label-width, 0);
        padding: 0;
        font-size: var(--stepper-label-size, inherit);
        font-weight: var(--stepper-label-weight, inherit);
        color: var(--stepper-label-color, inherit);
      }
      .step {
        min-width: 2.75rem;
        font-weight: 700;
      }
      output {
        min-width: 3.5rem;
        font-size: 0.875rem;
        font-variant-numeric: tabular-nums;
        text-align: center;
      }
    }
  `,
})
export class Stepper {
  readonly label = input.required<string>();
  /** What shows between the two buttons, such as "20 px". */
  readonly value = input.required<string>();
  readonly canDown = input(true);
  readonly canUp = input(true);
  readonly downLabel = input.required<string>();
  readonly upLabel = input.required<string>();
  readonly downText = input('A−');
  readonly upText = input('A+');
  /** -1 for the smaller step, 1 for the larger one. */
  readonly stepped = output<-1 | 1>();
}
