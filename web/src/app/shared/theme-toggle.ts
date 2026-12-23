import { Component, inject } from '@angular/core';
import { Theme, ThemeService } from '../core/theme.service';
import { STRINGS } from '../strings';
import { ChoiceGroup, ChoiceOption } from './choice-group';

/** Theme of the app: system, light or dark (spec 025), one choice out of three. */
@Component({
  selector: 'app-theme-toggle',
  imports: [ChoiceGroup],
  template: `
    <app-choice-group
      boxed
      hideLabel
      [label]="text.theme.label"
      [options]="options"
      [value]="themes.theme()"
      (chosen)="themes.set($event)"
    />
  `,
})
export class ThemeToggle {
  protected readonly themes = inject(ThemeService);
  protected readonly text = STRINGS;
  protected readonly options: readonly ChoiceOption<Theme>[] = [
    { value: 'system', label: STRINGS.theme.system },
    { value: 'light', label: STRINGS.theme.light },
    { value: 'dark', label: STRINGS.theme.dark },
  ];
}
