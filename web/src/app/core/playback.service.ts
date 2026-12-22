import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable, catchError, map, of } from 'rxjs';

export interface SavedPosition {
  file: string;
  positionSeconds: number;
  durationSeconds: number | null;
  updatedAt: string;
}

const PREFIX = 'audiobooks.position.';
/** A finished file (within this many seconds of the end) starts over next time. */
export const END_MARGIN = 5;

/**
 * Where the listener stopped, per audio file (spec 023). The API (database) is the source of
 * truth; localStorage keeps a copy so the page restores at once. The newer of the two wins.
 */
@Injectable({ providedIn: 'root' })
export class PlaybackService {
  private readonly http = inject(HttpClient);

  /** Every saved position of a book, newest first, local copies merged in. */
  load(book: string): Observable<SavedPosition[]> {
    return this.http.get<SavedPosition[]>(`/api/books/${encodeURIComponent(book)}/positions`).pipe(
      catchError(() => of<SavedPosition[]>([])),
      map((remote) => {
        // Ignore an unexpected answer instead of breaking the page.
        const list = Array.isArray(remote) ? remote : [];
        const merged = new Map<string, SavedPosition>(list.map((p) => [p.file, p]));
        for (const local of this.localAll(book)) {
          const other = merged.get(local.file);
          if (!other || Date.parse(local.updatedAt) > Date.parse(other.updatedAt)) {
            merged.set(local.file, local);
          }
        }
        return [...merged.values()].sort((a, b) => Date.parse(b.updatedAt) - Date.parse(a.updatedAt));
      }),
    );
  }

  saveLocal(book: string, file: string, position: number, duration: number | null): void {
    const value: SavedPosition = {
      file,
      positionSeconds: Math.round(position * 10) / 10,
      durationSeconds: duration,
      updatedAt: new Date().toISOString(),
    };
    try {
      localStorage.setItem(this.key(book, file), JSON.stringify(value));
    } catch {
      // Storage full or blocked: the API copy still works.
    }
  }

  saveRemote(book: string, file: string, position: number, duration: number | null, keepalive = false): void {
    const url = `/api/books/${encodeURIComponent(book)}/positions/${encodeURIComponent(file)}`;
    const body = { positionSeconds: Math.max(0, position), durationSeconds: duration && duration > 0 ? duration : null };
    if (keepalive) {
      // Page is closing: fetch with keepalive survives the unload (HttpClient would be cancelled).
      void fetch(url, {
        method: 'PUT',
        keepalive: true,
        headers: { 'Content-Type': 'application/json', 'X-Audiobooks': '1' },
        body: JSON.stringify(body),
      }).catch(() => undefined);
      return;
    }
    this.http.put(url, body).subscribe({ error: () => undefined });
  }

  clear(book: string, file: string): void {
    try {
      localStorage.removeItem(this.key(book, file));
    } catch {
      // ignore
    }
    this.http
      .delete(`/api/books/${encodeURIComponent(book)}/positions/${encodeURIComponent(file)}`)
      .subscribe({ error: () => undefined });
  }

  /** The local copy for one file, if any. */
  local(book: string, file: string): SavedPosition | null {
    return this.localAll(book).find((p) => p.file === file) ?? null;
  }

  private key(book: string, file: string): string {
    return `${PREFIX}${book}/${file}`;
  }

  private localAll(book: string): SavedPosition[] {
    const found: SavedPosition[] = [];
    try {
      for (let i = 0; i < localStorage.length; i++) {
        const key = localStorage.key(i);
        if (key?.startsWith(`${PREFIX}${book}/`)) {
          const value = JSON.parse(localStorage.getItem(key) ?? 'null') as SavedPosition | null;
          if (value && typeof value.positionSeconds === 'number' && typeof value.file === 'string') {
            found.push(value);
          }
        }
      }
    } catch {
      // ignore broken entries
    }
    return found;
  }
}
