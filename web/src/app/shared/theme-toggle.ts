import { Component, inject } from '@angular/core';
import { Theme, ThemeService } from '../core/theme.service';
import { STRINGS } from '../strings';

@Component({
  selector: 'app-theme-toggle',
  template: `
    <div class="toggle" role="radiogroup" [attr.aria-label]="text.theme.label">
      @for (option of options; track option.value) {
        <button
          type="button"
          role="radio"
          [attr.aria-checked]="themes.theme() === option.value"
          [class.on]="themes.theme() === option.value"
          (click)="themes.set(option.value)"
        >
          {{ option.label }}
        </button>
      }
    </div>
  `,
  styles: `
    .toggle {
      display: inline-flex;
      border: 2px solid var(--fg);
      border-radius: 0.5rem;
      overflow: hidden;
    }
    button {
      border: 0;
      background: transparent;
      color: var(--fg);
      padding: 0.3rem 0.7rem;
      font: inherit;
      font-size: 0.875rem;
      cursor: pointer;
    }
    button + button {
      border-left: 2px solid var(--fg);
    }
    button.on {
      background: var(--fg);
      color: var(--bg);
    }
  `,
})
export class ThemeToggle {
  protected readonly themes = inject(ThemeService);
  protected readonly text = STRINGS;
  protected readonly options: { value: Theme; label: string }[] = [
    { value: 'system', label: STRINGS.theme.system },
    { value: 'light', label: STRINGS.theme.light },
    { value: 'dark', label: STRINGS.theme.dark },
  ];
}
