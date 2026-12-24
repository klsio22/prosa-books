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
  chaptersReviewed: number;
  /** Narration choice kept in the book (spec 019 T2). */
  voice: string;
  speed: number;
  words: number;
  audioSeconds: number;
}

export interface Chapter {
  number: number;
  part: number;
  chapter: string;
  /** Printed title; empty in books made before spec 018. */
  title?: string;
  /** Pages of the PDF; null in an EPUB. */
  firstPage: number | null;
  lastPage: number | null;
  words: number | null;
  hasText: boolean;
  audioSeconds: number | null;
  audioUrl: string | null;
  /** Name offered when saving: book_title_capitulo_NN.mp3 */
  downloadName: string | null;
  /** Review of the current text (spec 026). */
  review: 'none' | 'reviewed' | 'changed';
  /** Sentence timing from Whisper exists (read along, spec 020 and 027). */
  hasTiming: boolean;
}

/** Start and end of each sentence in the chapter audio (read along, spec 027). */
export interface TimedSentence {
  p: number;
  s: number;
  text: string;
  start: number;
  end: number;
}

export interface AudioFile {
  name: string;
  kind: 'chapter' | 'book';
  size: number;
  url: string;
  downloadName: string;
}

export interface ExtractResult {
  number: number;
  status: 'created' | 'replaced' | 'skipped' | 'failed';
  words: number | null;
  message: string;
}

/** A chapter suggested for a file being added (spec 022 T3). */
export interface SuggestedChapter {
  title: string;
  part: number;
  firstPage: number | null;
  lastPage: number | null;
  /** Entry of the table of contents, in an EPUB. */
  item: number | null;
  words: number | null;
}

/** A file sent to the server that is not a book yet. */
export interface Upload {
  id: string;
  kind: BookKind;
  title: string;
  author: string;
  pages: number;
  origin: 'outline' | 'contents' | 'headings' | 'files' | 'none';
  chapters: SuggestedChapter[];
}

export interface NewBook {
  upload: string;
  title: string;
  author: string;
  chapters: Omit<SuggestedChapter, 'words'>[];
}

/** Book data served by the API (spec 016). */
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

  /** Send a PDF or EPUB: the body is the file itself. */
  upload(file: File): Observable<Upload> {
    return this.http.post<Upload>('/api/uploads', file, {
      headers: { 'Content-Type': 'application/octet-stream' },
    });
  }

  discardUpload(id: string): Observable<void> {
    return this.http.delete<void>(`/api/uploads/${encodeURIComponent(id)}`);
  }

  /** The clean texts of the book as an EPUB, to download. */
  epubUrl(slug: string): string {
    return `/api/books/${encodeURIComponent(slug)}/export.epub`;
  }

  uploadPageUrl(id: string, page: number): string {
    return `/api/uploads/${encodeURIComponent(id)}/pages/${page}.png`;
  }

  create(book: NewBook): Observable<{ slug: string; chapters: number }> {
    return this.http.post<{ slug: string; chapters: number }>('/api/books', book);
  }

  /** Delete the whole book: file, texts and audio. */
  deleteBook(slug: string): Observable<void> {
    return this.http.delete<void>(`/api/books/${encodeURIComponent(slug)}`);
  }

  /** removed: what the extractor left out of the text (footnotes, links). */
  text(slug: string, chapter: number): Observable<{ number: number; text: string; removed?: string[] }> {
    return this.http.get<{ number: number; text: string; removed?: string[] }>(
      `/api/books/${encodeURIComponent(slug)}/chapters/${chapter}/text`,
    );
  }

  audio(slug: string): Observable<AudioFile[]> {
    return this.http.get<AudioFile[]>(`/api/books/${encodeURIComponent(slug)}/audio`);
  }

  extract(slug: string, chapters: number[], overwrite: boolean): Observable<ExtractResult[]> {
    return this.http.post<ExtractResult[]>(`/api/books/${encodeURIComponent(slug)}/chapters/extract`, {
      chapters,
      overwrite,
    });
  }

  saveText(slug: string, chapter: number, text: string): Observable<{ number: number; words: number; backup: boolean }> {
    return this.http.put<{ number: number; words: number; backup: boolean }>(
      `/api/books/${encodeURIComponent(slug)}/chapters/${chapter}/text`,
      { text },
    );
  }

  saveVoice(slug: string, voice: string, speed: number): Observable<{ voice: string; speed: number }> {
    return this.http.put<{ voice: string; speed: number }>(`/api/books/${encodeURIComponent(slug)}/voice`, {
      voice,
      speed,
    });
  }

  timing(slug: string, chapter: number): Observable<{ sentences: TimedSentence[] }> {
    return this.http.get<{ sentences: TimedSentence[] }>(
      `/api/books/${encodeURIComponent(slug)}/chapters/${chapter}/timing`,
    );
  }

  whisperModels(): Observable<{ size: 'small' | 'medium'; ready: boolean }[]> {
    return this.http.get<{ size: 'small' | 'medium'; ready: boolean }[]>('/api/whisper-models');
  }

  /** Mark the current text of a chapter as reviewed, or remove the mark (spec 026). */
  setReviewed(slug: string, chapter: number, reviewed: boolean): Observable<unknown> {
    const url = `/api/books/${encodeURIComponent(slug)}/chapters/${chapter}/review`;
    return reviewed ? this.http.put(url, null) : this.http.delete(url);
  }

  /** Delete a chapter's audio (the whole book file is rebuilt) or move its text to the backups. */
  deleteChapterFile(slug: string, chapter: number, what: 'audio' | 'text'): Observable<void> {
    return this.http.delete<void>(`/api/books/${encodeURIComponent(slug)}/chapters/${chapter}/${what}`);
  }

  pageUrl(slug: string, page: number): string {
    return `/api/books/${encodeURIComponent(slug)}/pages/${page}.png`;
  }

  sampleUrl(voice: string): string {
    return `/api/voices/${encodeURIComponent(voice)}/sample`;
  }
}
