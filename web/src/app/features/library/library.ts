import {
  Component,
  DestroyRef,
  ElementRef,
  computed,
  effect,
  inject,
  signal,
  viewChild,
} from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { RouterLink } from '@angular/router';
import { catchError, map, of } from 'rxjs';
import { Book, BooksService } from '../../core/books.service';
import { Button } from '../../shared/button';
import { BookOpening, BookRequest } from '../../shared/book-opening';
import { STRINGS } from '../../strings';
import { KIND_LABEL, formatSeconds } from '../book/format';

type LibraryState =
  { status: 'loading' } | { status: 'error' } | { status: 'ready'; books: Book[] };

const MAX_PER_SHELF = 4;

/** A place on a shelf: a book, or the slot to add one (book null). */
interface Place {
  key: string;
  book: Book | null;
}

@Component({
  selector: 'app-library',
  imports: [RouterLink, Button],
  templateUrl: './library.html',
  styleUrl: './library.css',
})
export class Library {
  protected readonly text = STRINGS.library;
  protected readonly common = STRINGS.common;
  protected readonly tagline = STRINGS.tagline;
  protected readonly kindLabel = KIND_LABEL;
  protected readonly formatSeconds = formatSeconds;

  protected readonly state = toSignal(
    inject(BooksService)
      .list()
      .pipe(
        map((books): LibraryState => ({ status: 'ready', books })),
        catchError(() => of<LibraryState>({ status: 'error' })),
      ),
    { initialValue: { status: 'loading' } as LibraryState },
  );

  /** Books whose cover image could not be made: they get a plain cover with the title. */
  protected readonly noCover = signal(new Set<string>());

  // The bookcase (spec 027 T4): as many columns as fit the width, and at least as many shelves as
  // fit the height, so empty shelves fill the page without scrolling.
  private readonly caseEl = viewChild<ElementRef<HTMLElement>>('case');
  protected readonly columns = signal(1);
  private readonly fitRows = signal(1);
  protected readonly bookCount = computed(() => {
    const s = this.state();
    return s.status === 'ready' ? s.books.length : 0;
  });
  protected readonly shelves = computed<Place[][]>(() => {
    const s = this.state();
    const books = s.status === 'ready' ? s.books : [];
    const places: Place[] = [
      ...books.map((b) => ({ key: b.slug, book: b })),
      { key: '+add', book: null },
    ];
    const cols = this.columns();
    const rows: Place[][] = [];
    for (let i = 0; i < places.length; i += cols) {
      rows.push(places.slice(i, i + cols));
    }
    while (rows.length < this.fitRows()) {
      rows.push([]);
    }
    return rows;
  });

  private readonly opening = inject(BookOpening);

  constructor() {
    // Opening animation (spec 027 T6): a capture listener on the case runs before the links'
    // own router handling, so a taken click never navigates twice. The links keep their href.
    const onClick = (event: MouseEvent) => {
      const link = (event.target as Element | null)?.closest<HTMLElement>('a[data-open]');
      const request = link ? this.requestFor(link.dataset['slug'] ?? '') : null;
      if (request && this.opening.open(event, request)) {
        event.preventDefault();
        event.stopPropagation();
      }
    };
    let listening: HTMLElement | null = null;
    // Back from the reader: when the shelf is laid out, the book closes into its place.
    effect(() => {
      const el = this.caseEl()?.nativeElement;
      if (el && el !== listening) {
        listening?.removeEventListener('click', onClick, true);
        el.addEventListener('click', onClick, true);
        listening = el;
      }
      const slug = this.opening.pendingClose;
      if (el && slug && this.state().status === 'ready') {
        this.shelves();
        // After the columns are measured and the books have moved to their shelves.
        requestAnimationFrame(() =>
          setTimeout(() => {
            const request = this.requestFor(slug);
            if (request) {
              this.opening.closeInto(request);
            }
          }, 60),
        );
      }
    });
    inject(DestroyRef).onDestroy(() => listening?.removeEventListener('click', onClick, true));
    // Not every environment has ResizeObserver (tests): then one column and one shelf.
    const observer =
      typeof ResizeObserver === 'undefined'
        ? null
        : new ResizeObserver(([entry]) => this.measure(entry.target as HTMLElement));
    const onResize = () => {
      const el = this.caseEl()?.nativeElement;
      if (el) {
        this.measure(el);
      }
    };
    window.addEventListener('resize', onResize);
    inject(DestroyRef).onDestroy(() => {
      observer?.disconnect();
      window.removeEventListener('resize', onResize);
    });
    effect(() => {
      const el = this.caseEl()?.nativeElement;
      if (el) {
        observer?.observe(el);
      }
    });
  }

  /** Columns and shelves from the size of the case; sizes come from the CSS (in rem). */
  private measure(el: HTMLElement): void {
    const style = getComputedStyle(el);
    const rem = parseFloat(getComputedStyle(document.documentElement).fontSize) || 16;
    const colMin = (parseFloat(style.getPropertyValue('--col-min')) || 24) * rem;
    const rowMin = (parseFloat(style.getPropertyValue('--row-min')) || 17) * rem;
    const width = el.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
    // The free height of the window under the title, not the case's own height (it grows with its shelves).
    const shell = el.closest('app-root');
    const below = shell ? parseFloat(getComputedStyle(shell).paddingBottom) || 0 : 0;
    const top = el.getBoundingClientRect().top + window.scrollY;
    const height =
      window.innerHeight -
      top -
      below -
      parseFloat(style.paddingTop) -
      parseFloat(style.paddingBottom);
    // At most four books on a shelf (owner, 2026-12-22); more books make new shelves.
    this.columns.set(Math.min(MAX_PER_SHELF, Math.max(1, Math.floor(width / colMin))));
    this.fitRows.set(Math.max(1, Math.floor((height + 1) / rowMin)));
  }

  /** The book on the shelf and what its cover shows, for the opening animation. */
  private requestFor(slug: string): BookRequest | null {
    // Slugs are only lowercase letters, digits and hyphens (API pattern): safe in a selector.
    const el = this.caseEl()?.nativeElement;
    const book = slug ? el?.querySelector<HTMLElement>(`a.book[data-slug="${slug}"]`) : null;
    if (!book) {
      return null;
    }
    const label = book.closest('.stand')?.querySelector('.label');
    const img = book.querySelector('img');
    return {
      slug,
      book,
      cover: img && img.complete && img.naturalWidth > 0 ? img.currentSrc || img.src : null,
      title: label?.querySelector('h2')?.textContent?.trim() ?? '',
      author: label?.querySelector('.author')?.textContent?.trim() ?? '',
    };
  }

  protected coverFailed(slug: string): void {
    this.noCover.update((set) => new Set(set).add(slug));
  }
}
