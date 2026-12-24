import { HttpErrorResponse } from '@angular/common/http';
import { Component, DestroyRef, computed, inject, signal } from '@angular/core';
import { Router } from '@angular/router';
import { catchError, concatMap, from, map, of, tap } from 'rxjs';
import { BooksService, ExtractResult, SuggestedChapter, Upload } from '../../core/books.service';
import { ToastService } from '../../core/toast.service';
import { BackLink } from '../../shared/back-link';
import { Button } from '../../shared/button';
import { Card } from '../../shared/card';
import { StatusPill } from '../../shared/status-pill';
import { STRINGS } from '../../strings';
import { KIND_LABEL } from '../book/format';

const MAX_BYTES = 200 * 1024 * 1024;
const EXTRACT_AT_ONCE = 5;

type Row = SuggestedChapter & { id: number };
type NumberField = 'part' | 'firstPage' | 'lastPage';

/** Add a book (spec 022 T3): choose the file, correct title and chapters, put it on the shelf. */
@Component({
  selector: 'app-add-book',
  imports: [BackLink, Button, Card, StatusPill],
  templateUrl: './add.html',
  styleUrl: './add.css',
})
export class AddBook {
  protected readonly text = STRINGS.add;
  protected readonly back = STRINGS.book.back;
  protected readonly pageText = STRINGS.book;
  protected readonly kindLabel = KIND_LABEL;

  private readonly api = inject(BooksService);
  private readonly toasts = inject(ToastService);
  private readonly router = inject(Router);

  /** Name of the file being read, while it is. */
  protected readonly sending = signal<string | null>(null);
  protected readonly error = signal('');
  protected readonly dragging = signal(false);
  protected readonly upload = signal<Upload | null>(null);

  protected readonly title = signal('');
  protected readonly author = signal('');
  protected readonly rows = signal<Row[]>([]);
  private nextId = 0;
  private added = false;

  /** Page shown beside the list: the last page number touched. */
  protected readonly page = signal(1);
  protected readonly pageUrl = computed(() => {
    const file = this.upload();
    // While saving the upload becomes a book, and its pages are gone.
    return file && file.kind !== 'epub' && !this.saving() ? this.api.uploadPageUrl(file.id, this.page()) : null;
  });

  protected readonly saving = signal(false);
  protected readonly progress = signal<{ done: number; total: number } | null>(null);

  /** The first thing to correct, said next to the button; empty when the book can be added. */
  protected readonly problem = computed(() => {
    const file = this.upload();
    if (!file) {
      return '';
    }
    if (!this.title().trim()) {
      return this.text.needTitle;
    }
    const rows = this.rows();
    if (!rows.length) {
      return this.text.needChapters;
    }
    for (const [i, row] of rows.entries()) {
      if (!row.title.trim()) {
        return this.text.badTitle(i + 1);
      }
      if (!(row.part >= 1 && row.part <= 99)) {
        return this.text.badPart(i + 1);
      }
      if (file.kind !== 'epub' && !this.goodPages(row, file.pages)) {
        return this.text.badPages(i + 1, file.pages);
      }
    }
    return '';
  });

  constructor() {
    inject(DestroyRef).onDestroy(() => this.discard());
  }

  protected goodPages(row: Row, pages: number): boolean {
    const { firstPage, lastPage } = row;
    return !!firstPage && !!lastPage && firstPage >= 1 && firstPage <= lastPage && lastPage <= pages;
  }

  protected chosen(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];
    input.value = ''; // the same file can be chosen again
    if (file) {
      this.send(file);
    }
  }

  protected dropped(event: DragEvent): void {
    event.preventDefault();
    this.dragging.set(false);
    const file = event.dataTransfer?.files[0];
    if (file) {
      this.send(file);
    }
  }

  protected send(file: File): void {
    if (this.sending()) {
      return;
    }
    this.error.set('');
    if (file.size > MAX_BYTES) {
      this.error.set(this.text.tooBig);
      return;
    }
    this.sending.set(file.name);
    this.api.upload(file).subscribe({
      next: (found) => {
        this.sending.set(null);
        this.upload.set(found);
        this.title.set(found.title || file.name.replace(/\.(pdf|epub)$/i, '').replace(/[_-]+/g, ' '));
        this.author.set(found.author);
        this.rows.set(found.chapters.map((c) => ({ ...c, id: this.nextId++ })));
        if (!found.chapters.length && found.kind === 'pdf-text') {
          this.addRow(this.text.whole, 1, found.pages);
        }
        this.page.set(this.rows()[0]?.firstPage ?? 1);
      },
      error: (err: HttpErrorResponse) => {
        this.sending.set(null);
        this.error.set(messageOf(err, this.text.failed));
      },
    });
  }

  /** Back to choosing a file; the one sent is deleted. */
  protected another(): void {
    this.discard();
    this.upload.set(null);
    this.rows.set([]);
  }

  private discard(): void {
    const file = this.upload();
    if (file && !this.added) {
      this.api.discardUpload(file.id).subscribe({ error: () => undefined }); // the server cleans it later
    }
  }

  protected setTitle(row: Row, event: Event): void {
    this.change(row, { title: (event.target as HTMLInputElement).value });
  }

  protected setNumber(row: Row, field: NumberField, event: Event): void {
    const value = (event.target as HTMLInputElement).valueAsNumber;
    const number = Number.isInteger(value) ? value : 0;
    this.change(row, { [field]: number });
    if (field !== 'part') {
      this.show(number);
    }
  }

  private change(row: Row, values: Partial<Row>): void {
    this.rows.update((rows) => rows.map((r) => (r.id === row.id ? { ...r, ...values } : r)));
  }

  protected remove(row: Row): void {
    this.rows.update((rows) => rows.filter((r) => r.id !== row.id));
  }

  protected addChapter(): void {
    const last = this.rows().at(-1);
    const pages = this.upload()?.pages ?? 1;
    this.addRow('', Math.min((last?.lastPage ?? 0) + 1, pages), pages, last?.part ?? 1);
  }

  private addRow(title: string, firstPage: number, lastPage: number, part = 1): void {
    this.rows.update((rows) => [
      ...rows,
      { id: this.nextId++, title, part, firstPage, lastPage, item: null, words: null },
    ]);
  }

  /** Show a page beside the list, when it exists. */
  protected show(page: number | null): void {
    if (page && page >= 1 && page <= (this.upload()?.pages ?? 0)) {
      this.page.set(page);
    }
  }

  protected save(): void {
    const file = this.upload();
    if (!file || this.problem() || this.saving()) {
      return;
    }
    this.saving.set(true);
    const title = this.title().trim();
    const chapters = this.rows().map((r) => ({
      title: r.title.trim(),
      part: r.part,
      firstPage: r.firstPage,
      lastPage: r.lastPage,
      item: r.item,
    }));
    this.api.create({ upload: file.id, title, author: this.author().trim(), chapters }).subscribe({
      next: (book) => {
        this.added = true; // it is a book now: nothing to discard
        this.extractAll(book.slug, book.chapters, title);
      },
      error: (err: HttpErrorResponse) => {
        this.saving.set(false);
        this.toasts.show('error', messageOf(err, this.text.saveFailed));
      },
    });
  }

  /** The texts, a few chapters at a time, so the page can say how far it is. */
  private extractAll(slug: string, total: number, title: string): void {
    const groups: number[][] = [];
    for (let n = 1; n <= total; n += EXTRACT_AT_ONCE) {
      groups.push(Array.from({ length: Math.min(EXTRACT_AT_ONCE, total - n + 1) }, (_, i) => n + i));
    }
    let done = 0;
    let missing = 0;
    this.progress.set({ done, total });
    from(groups)
      .pipe(
        concatMap((group) =>
          this.api.extract(slug, group, false).pipe(
            map((results: ExtractResult[]) => results.filter((r) => r.status === 'failed').length),
            catchError(() => of(group.length)),
            tap((failed) => {
              missing += failed;
              done += group.length;
              this.progress.set({ done, total });
            }),
          ),
        ),
      )
      .subscribe({
        complete: () => {
          if (missing) {
            this.toasts.show('warning', this.text.addedPartly(missing));
          } else {
            this.toasts.show('success', this.text.added(title));
          }
          void this.router.navigate(['/ler', slug]);
        },
      });
  }
}

/** The server's own words when it has them (they are in Portuguese); never a list of field errors. */
function messageOf(err: HttpErrorResponse, fallback: string): string {
  const detail: unknown = (err.error as { detail?: unknown } | null)?.detail;
  return typeof detail === 'string' && [409, 413, 415, 422, 507].includes(err.status) ? detail : fallback;
}
