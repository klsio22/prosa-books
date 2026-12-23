import { HttpClient } from '@angular/common/http';
import { DestroyRef, Injectable, inject } from '@angular/core';
import { DOCUMENT } from '@angular/common';
import { Observable, catchError, map, of } from 'rxjs';

/** Where the reader stopped: the chapter and the paragraph (from 0) at the top of the screen. */
export interface ReadingPlace {
  chapter: number;
  paragraph: number;
}

interface Saved extends ReadingPlace {
  updatedAt: string;
}

const PREFIX = 'audiobooks.reading.';
const REMOTE_EVERY_MS = 2000;

/**
 * Where the reader stopped, per book (spec 027). The API (database) is the source of truth;
 * localStorage keeps a copy so it works without the database. The newer one wins. The page is
 * kept as a paragraph, not a page number: pages change with the font size and the window.
 */
@Injectable({ providedIn: 'root' })
export class ReadingPlaceService {
  private readonly http = inject(HttpClient);
  /** The latest place not sent to the API yet (sends are spaced while the reader turns pages). */
  private pending: { book: string; place: ReadingPlace } | null = null;
  private timer: ReturnType<typeof setTimeout> | null = null;
  private lastSent = 0;

  constructor() {
    const doc = inject(DOCUMENT);
    const onHide = () => {
      if (doc.visibilityState === 'hidden') {
        this.flush(true);
      }
    };
    doc.addEventListener('visibilitychange', onHide);
    inject(DestroyRef).onDestroy(() => doc.removeEventListener('visibilitychange', onHide));
  }

  /** The place to open, or null when the book was never opened. */
  load(book: string): Observable<ReadingPlace | null> {
    return this.http.get<Saved | null>(this.url(book)).pipe(
      catchError(() => of(null)),
      map((remote) => {
        const options = [remote, this.local(book)].filter(good);
        options.sort((a, b) => Date.parse(b.updatedAt) - Date.parse(a.updatedAt));
        const best = options[0];
        return best ? { chapter: best.chapter, paragraph: best.paragraph ?? 0 } : null;
      }),
    );
  }

  /** Save at once in the browser; to the API at most every 2 s (the last place always goes). */
  save(book: string, chapter: number, paragraph = 0): void {
    const place = { chapter, paragraph: Math.max(0, Math.floor(paragraph)) };
    try {
      localStorage.setItem(PREFIX + book, JSON.stringify({ ...place, updatedAt: new Date().toISOString() }));
    } catch {
      // Storage full or blocked: the API copy still works.
    }
    if (this.pending && this.pending.book !== book) {
      this.flush(false);
    }
    this.pending = { book, place };
    const wait = this.lastSent + REMOTE_EVERY_MS - Date.now();
    if (wait <= 0) {
      this.flush(false);
    } else if (!this.timer) {
      this.timer = setTimeout(() => this.flush(false), wait);
    }
  }

  /** Send the pending place now; `keepalive` when the page is closing (HttpClient would be cancelled). */
  flush(keepalive: boolean): void {
    if (this.timer) {
      clearTimeout(this.timer);
      this.timer = null;
    }
    const pending = this.pending;
    if (!pending) {
      return;
    }
    this.pending = null;
    this.lastSent = Date.now();
    if (keepalive) {
      void fetch(this.url(pending.book), {
        method: 'PUT',
        keepalive: true,
        headers: { 'Content-Type': 'application/json', 'X-Audiobooks': '1' },
        body: JSON.stringify(pending.place),
      }).catch(() => undefined);
      return;
    }
    this.http.put(this.url(pending.book), pending.place).subscribe({ error: () => undefined });
  }

  private local(book: string): Saved | null {
    try {
      return JSON.parse(localStorage.getItem(PREFIX + book) ?? 'null') as Saved | null;
    } catch {
      return null;
    }
  }

  private url(book: string): string {
    return `/api/books/${encodeURIComponent(book)}/reading`;
  }
}

function good(p: Saved | null): p is Saved {
  return (
    !!p &&
    Number.isInteger(p.chapter) &&
    p.chapter >= 1 &&
    (p.paragraph === undefined || (Number.isInteger(p.paragraph) && p.paragraph >= 0)) &&
    !Number.isNaN(Date.parse(p.updatedAt))
  );
}
