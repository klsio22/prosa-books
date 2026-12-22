import { Component, inject } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { RouterLink } from '@angular/router';
import { catchError, map, of } from 'rxjs';
import { Book, BooksService } from '../../core/books.service';
import { STRINGS } from '../../strings';
import { KIND_LABEL, formatSeconds } from '../book/format';

type LibraryState =
  { status: 'loading' } | { status: 'error' } | { status: 'ready'; books: Book[] };

@Component({
  selector: 'app-library',
  imports: [RouterLink],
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
}
