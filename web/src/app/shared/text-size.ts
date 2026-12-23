import { Component, inject } from '@angular/core';
import { TextSizeService } from '../core/text-size.service';
import { STRINGS } from '../strings';
import { Stepper } from './stepper';

/** "Tamanho do texto do site" (spec 027), next to the theme choice. */
@Component({
  selector: 'app-text-size',
  imports: [Stepper],
  template: `
    <app-stepper
      class="size"
      [label]="text.label"
      [value]="text.value(sizes.size())"
      [canDown]="sizes.canShrink()"
      [canUp]="sizes.canGrow()"
      [downLabel]="text.smaller"
      [upLabel]="text.larger"
      (stepped)="sizes.step($event)"
    />
  `,
  styles: `
    .size {
      margin-top: 0.75rem;
      --stepper-label-flex: 1;
      --stepper-label-size: 0.875rem;
      --stepper-label-weight: 600;
    }
  `,
})
export class TextSize {
  protected readonly sizes = inject(TextSizeService);
  protected readonly text = STRINGS.textSize;
}
