import { DOCUMENT } from '@angular/common';
import { Injectable, computed, effect, inject, signal } from '@angular/core';

const STORAGE_KEY = 'audiobooks.textSize';
/** Text sizes of the app (not of the book), in pixels; applied as a percentage of the browser's 16 px. */
export const TEXT_SIZES = [16, 18, 20, 22] as const;
export type TextSize = (typeof TEXT_SIZES)[number];
const DEFAULT_SIZE: TextSize = 18;

/** The app's text size, kept in localStorage and applied to <html>, so everything sized in rem follows. */
@Injectable({ providedIn: 'root' })
export class TextSizeService {
  private readonly document = inject(DOCUMENT);
  readonly size = signal<TextSize>(this.read());
  readonly canShrink = computed(() => this.size() > TEXT_SIZES[0]);
  readonly canGrow = computed(() => this.size() < TEXT_SIZES[TEXT_SIZES.length - 1]);

  constructor() {
    effect(() => {
      const size = this.size();
      // A percentage keeps the browser's own text setting in play (WCAG 1.4.4).
      this.document.documentElement.style.fontSize = `${(size / 16) * 100}%`;
      try {
        this.document.defaultView?.localStorage.setItem(STORAGE_KEY, String(size));
      } catch {
        // Storage can be blocked; the size still works for this visit.
      }
    });
  }

  step(direction: 1 | -1): void {
    const index = TEXT_SIZES.indexOf(this.size()) + direction;
    if (index >= 0 && index < TEXT_SIZES.length) {
      this.size.set(TEXT_SIZES[index]);
    }
  }

  private read(): TextSize {
    try {
      const saved = Number(this.document.defaultView?.localStorage.getItem(STORAGE_KEY));
      return (TEXT_SIZES as readonly number[]).includes(saved) ? (saved as TextSize) : DEFAULT_SIZE;
    } catch {
      return DEFAULT_SIZE;
    }
  }
}
