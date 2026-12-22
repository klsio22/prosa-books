import { DOCUMENT } from '@angular/common';
import { Injectable, effect, inject, signal } from '@angular/core';

export type Theme = 'system' | 'light' | 'dark';

const STORAGE_KEY = 'audiobooks.theme';
const THEMES: readonly Theme[] = ['system', 'light', 'dark'];

/** Light, dark or system theme, kept in localStorage and applied as <html data-theme>. */
@Injectable({ providedIn: 'root' })
export class ThemeService {
  private readonly document = inject(DOCUMENT);
  readonly theme = signal<Theme>(this.read());

  constructor() {
    effect(() => {
      const theme = this.theme();
      const root = this.document.documentElement;
      if (theme === 'system') {
        root.removeAttribute('data-theme');
      } else {
        root.setAttribute('data-theme', theme);
      }
      try {
        this.document.defaultView?.localStorage.setItem(STORAGE_KEY, theme);
      } catch {
        // Storage can be blocked; the theme still works for this visit.
      }
    });
  }

  set(theme: Theme): void {
    this.theme.set(theme);
  }

  private read(): Theme {
    try {
      const saved = this.document.defaultView?.localStorage.getItem(STORAGE_KEY);
      return THEMES.includes(saved as Theme) ? (saved as Theme) : 'system';
    } catch {
      return 'system';
    }
  }
}
