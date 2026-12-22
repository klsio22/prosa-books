import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

export type BookKind = 'pdf-text' | 'pdf-scan' | 'epub';

export interface Book {
  slug: string;
  title: string;
  author: string;
  kind: BookKind;
  pages: number;
  chapters: number;
  chaptersWithText: number;
  chaptersWithAudio: number;
  words: number;
  audioSeconds: number;
}

export interface Chapter {
  number: number;
  part: number;
  chapter: string;
  firstPage: number;
  lastPage: number;
  words: number | null;
  hasText: boolean;
  audioSeconds: number | null;
  audioUrl: string | null;
  /** Name offered when saving: book_title_capitulo_NN.mp3 */
  downloadName: string | null;
}

export interface AudioFile {
  name: string;
  kind: 'chapter' | 'book';
  size: number;
  url: string;
  downloadName: string;
}

/** Read only book data served by the API (spec 016). */
@Injectable({ providedIn: 'root' })
export class BooksService {
  private readonly http = inject(HttpClient);

  list(): Observable<Book[]> {
    return this.http.get<Book[]>('/api/books');
  }

  get(slug: string): Observable<Book> {
    return this.http.get<Book>(`/api/books/${encodeURIComponent(slug)}`);
  }

  chapters(slug: string): Observable<Chapter[]> {
    return this.http.get<Chapter[]>(`/api/books/${encodeURIComponent(slug)}/chapters`);
  }

  text(slug: string, chapter: number): Observable<{ number: number; text: string }> {
    return this.http.get<{ number: number; text: string }>(
      `/api/books/${encodeURIComponent(slug)}/chapters/${chapter}/text`,
    );
  }

  audio(slug: string): Observable<AudioFile[]> {
    return this.http.get<AudioFile[]>(`/api/books/${encodeURIComponent(slug)}/audio`);
  }

  pageUrl(slug: string, page: number): string {
    return `/api/books/${encodeURIComponent(slug)}/pages/${page}.png`;
  }

  sampleUrl(voice: string): string {
    return `/api/voices/${encodeURIComponent(voice)}/sample`;
  }
}
