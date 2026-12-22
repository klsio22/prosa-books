import { HttpErrorResponse } from '@angular/common/http';
import { Component, DestroyRef, computed, inject, signal } from '@angular/core';
import { toObservable, toSignal } from '@angular/core/rxjs-interop';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { catchError, combineLatest, forkJoin, map, of, startWith, switchMap } from 'rxjs';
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
  /** Bumped after a change (extract, save) to load the book again. */
  private readonly reload = signal(0);

  protected readonly state = toSignal(
    combineLatest([
      inject(ActivatedRoute).paramMap.pipe(map((params) => params.get('slug') ?? '')),
      toObservable(this.reload),
    ]).pipe(
      switchMap(([slug], index) =>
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
          // Only the first load shows "loading"; a reload keeps the page on screen.
          (source) => (index === 0 ? source.pipe(startWith<PageState>({ status: 'loading' })) : source),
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
  private readonly textReload = signal(0);
  protected readonly reviewText = toSignal(
    combineLatest([toObservable(this.reviewChapter), toObservable(this.textReload)]).pipe(
      switchMap(([chapter]) => {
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

  /** Text typed in the review panel; null while it matches the saved text. */
  protected readonly draft = signal<string | null>(null);
  protected readonly dirty = computed(() => this.draft() !== null && this.draft() !== this.reviewText());
  protected readonly saving = signal(false);

  // Extraction.
  protected readonly overwrite = signal(false);
  protected readonly extracting = signal(false);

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
    this.draft.set(null);
  }

  protected edit(event: Event): void {
    this.draft.set((event.target as HTMLTextAreaElement).value);
  }

  protected extractSelected(): void {
    const d = this.data();
    const chapters = [...this.selected()].sort((a, b) => a - b);
    if (!d || chapters.length === 0 || this.extracting()) {
      return;
    }
    this.extracting.set(true);
    this.api.extract(d.book.slug, chapters, this.overwrite()).subscribe({
      next: (results) => {
        this.extracting.set(false);
        const done = results.filter((r) => r.status === 'created' || r.status === 'replaced');
        const skipped = results.filter((r) => r.status === 'skipped');
        const failed = results.filter((r) => r.status === 'failed');
        if (done.length) {
          this.toasts.show('success', this.text.extracted(done.length));
          this.reviewNumber.set(done[0].number);
          this.draft.set(null);
        }
        if (skipped.length) {
          this.toasts.show('warning', this.text.skipped(skipped.length));
        }
        if (failed.length) {
          const list = failed.map((r) => `${r.number} (${r.message})`).join(', ');
          this.toasts.show('error', this.text.extractFailed(list));
        }
        this.selected.set(new Set());
        this.reload.update((n) => n + 1);
        this.textReload.update((n) => n + 1);
      },
      error: () => {
        this.extracting.set(false);
        this.toasts.show('error', this.text.extractFailed(chapters.join(', ')));
      },
    });
  }

  protected save(): void {
    const d = this.data();
    const chapter = this.reviewChapter();
    const text = this.draft();
    if (!d || !chapter || text === null || this.saving()) {
      return;
    }
    this.saving.set(true);
    this.api.saveText(d.book.slug, chapter.number, text).subscribe({
      next: (result) => {
        this.saving.set(false);
        this.toasts.show('success', result.backup ? this.text.saved : this.text.savedFirst);
        this.draft.set(null);
        this.reload.update((n) => n + 1);
        this.textReload.update((n) => n + 1);
      },
      error: () => {
        this.saving.set(false);
        this.toasts.show('error', this.text.saveFailed);
      },
    });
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
