import { HttpErrorResponse } from '@angular/common/http';
import { Component, DestroyRef, computed, inject, signal } from '@angular/core';
import { toObservable, toSignal } from '@angular/core/rxjs-interop';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { catchError, forkJoin, map, of, startWith, switchMap } from 'rxjs';
import { AudioFile, Book, BooksService, Chapter } from '../../core/books.service';
import { ToastService } from '../../core/toast.service';
import { STRINGS } from '../../strings';
import {
  KIND_LABEL,
  KOKORO_SPEED,
  VOICES,
  chapterLabel,
  estimatedAudioSeconds,
  formatSeconds,
  partLabel,
} from './format';

interface Loaded {
  status: 'ready';
  book: Book;
  chapters: Chapter[];
  files: AudioFile[];
}
type PageState = { status: 'loading' } | { status: 'notFound' } | { status: 'error' } | Loaded;

@Component({
  selector: 'app-book',
  imports: [RouterLink],
  templateUrl: './book.html',
  styleUrl: './book.css',
})
export class BookPage {
  protected readonly text = STRINGS.book;
  protected readonly common = STRINGS.common;
  protected readonly kindLabel = KIND_LABEL;
  protected readonly voices = VOICES;
  protected readonly formatSeconds = formatSeconds;
  protected readonly chapterLabel = chapterLabel;
  protected readonly partLabel = partLabel;

  private readonly api = inject(BooksService);
  private readonly toasts = inject(ToastService);

  protected readonly state = toSignal(
    inject(ActivatedRoute).paramMap.pipe(
      map((params) => params.get('slug') ?? ''),
      switchMap((slug) =>
        forkJoin({
          book: this.api.get(slug),
          chapters: this.api.chapters(slug),
          files: this.api.audio(slug).pipe(catchError(() => of<AudioFile[]>([]))),
        }).pipe(
          map((data): PageState => ({ status: 'ready', ...data })),
          catchError((err: HttpErrorResponse) =>
            of<PageState>({
              status: err.status === 404 || err.status === 422 ? 'notFound' : 'error',
            }),
          ),
          startWith<PageState>({ status: 'loading' }),
        ),
      ),
    ),
    { initialValue: { status: 'loading' } as PageState },
  );

  protected readonly data = computed(() => {
    const s = this.state();
    return s.status === 'ready' ? s : null;
  });

  protected readonly parts = computed(() => {
    const groups = new Map<number, Chapter[]>();
    for (const c of this.data()?.chapters ?? []) {
      groups.set(c.part, [...(groups.get(c.part) ?? []), c]);
    }
    return [...groups.entries()].map(([part, chapters]) => ({ part, chapters }));
  });

  protected readonly withText = computed(() =>
    (this.data()?.chapters ?? []).filter((c) => c.hasText),
  );
  protected readonly withAudio = computed(() =>
    (this.data()?.chapters ?? []).filter((c) => c.audioUrl),
  );
  protected readonly fullBook = computed(
    () => this.data()?.files.find((f) => f.kind === 'book') ?? null,
  );

  /** Words of chapters that have text but no audio yet: what is left to narrate. */
  private readonly wordsToNarrate = computed(() =>
    this.withText()
      .filter((c) => !c.audioUrl)
      .reduce((sum, c) => sum + (c.words ?? 0), 0),
  );
  protected readonly audioToMake = computed(() => estimatedAudioSeconds(this.wordsToNarrate()));
  protected readonly generationTime = computed(() => this.audioToMake() / KOKORO_SPEED);

  // Local choices (saved by the backend in the next step).
  protected readonly selected = signal<ReadonlySet<number>>(new Set());
  protected readonly voice = signal('pm_santa');
  protected readonly speed = signal(1);

  // Review panel.
  protected readonly reviewNumber = signal<number | null>(null);
  protected readonly reviewChapter = computed(() => {
    const list = this.withText();
    const wanted = this.reviewNumber();
    return list.find((c) => c.number === wanted) ?? list[0] ?? null;
  });
  private readonly pageChoice = signal<{ chapter: number; page: number } | null>(null);
  protected readonly page = computed(() => {
    const chapter = this.reviewChapter();
    const choice = this.pageChoice();
    if (!chapter) {
      return null;
    }
    return choice && choice.chapter === chapter.number ? choice.page : chapter.firstPage;
  });
  protected readonly pageUrl = computed(() => {
    const d = this.data();
    const p = this.page();
    return d && p ? this.api.pageUrl(d.book.slug, p) : null;
  });
  protected readonly reviewText = toSignal(
    toObservable(this.reviewChapter).pipe(
      switchMap((chapter) => {
        const d = this.data();
        if (!chapter || !d) {
          return of('');
        }
        return this.api.text(d.book.slug, chapter.number).pipe(
          map((t) => t.text),
          catchError(() => of('')),
          startWith(STRINGS.common.loading),
        );
      }),
    ),
    { initialValue: '' },
  );

  // Audio.
  protected readonly playing = signal<{ label: string; src: string } | null>(null);
  protected readonly sampleVoice = signal<string | null>(null);
  private sample?: HTMLAudioElement;

  constructor() {
    inject(DestroyRef).onDestroy(() => this.sample?.pause());
  }

  protected toggle(number: number): void {
    this.selected.update((set) => {
      const next = new Set(set);
      if (next.has(number)) {
        next.delete(number);
      } else {
        next.add(number);
      }
      return next;
    });
  }

  protected chooseReview(event: Event): void {
    this.reviewNumber.set(Number((event.target as HTMLSelectElement).value));
  }

  protected movePage(step: number): void {
    const chapter = this.reviewChapter();
    const current = this.page();
    if (!chapter || current === null) {
      return;
    }
    const page = Math.min(chapter.lastPage, Math.max(chapter.firstPage, current + step));
    this.pageChoice.set({ chapter: chapter.number, page });
  }

  protected setSpeed(event: Event): void {
    this.speed.set(Number((event.target as HTMLInputElement).value));
  }

  protected play(label: string, src: string): void {
    this.playing.set({ label, src });
  }

  protected toggleSample(voice: string): void {
    this.sample?.pause();
    if (this.sampleVoice() === voice) {
      this.sampleVoice.set(null);
      return;
    }
    this.sampleVoice.set(voice);
    const audio = new Audio(this.api.sampleUrl(voice));
    audio.onended = () => this.sampleVoice.set(null);
    this.sample = audio;
    // play() returns a Promise in browsers; guard for environments that return nothing.
    Promise.resolve(audio.play()).catch(() => {
      this.sampleVoice.set(null);
      this.audioFailed();
    });
  }

  protected audioFailed(): void {
    this.toasts.show('error', STRINGS.common.audioError);
  }
}
