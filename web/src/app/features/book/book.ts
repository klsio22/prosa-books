import { HttpErrorResponse } from '@angular/common/http';
import { Component, DestroyRef, computed, effect, inject, signal, untracked } from '@angular/core';
import { toObservable, toSignal } from '@angular/core/rxjs-interop';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { catchError, combineLatest, forkJoin, map, of, startWith, switchMap } from 'rxjs';
import { AudioFile, Book, BooksService, Chapter } from '../../core/books.service';
import { Job, JobsService } from '../../core/jobs.service';
import { PlaybackService, SavedPosition } from '../../core/playback.service';
import { ResumePlayback } from '../../shared/resume-playback.directive';
import { ConfirmDialog } from '../../shared/confirm-dialog';
import { NgTemplateOutlet } from '@angular/common';
import { ToastService } from '../../core/toast.service';
import { JobBar } from '../../shared/job-bar';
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
  imports: [RouterLink, JobBar, ResumePlayback, ConfirmDialog, NgTemplateOutlet],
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
  protected readonly voiceStatus = signal('');
  private voiceFor = '';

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
  protected readonly playing = signal<{
    label: string;
    src: string;
    file: string;
    startAt: number;
    autoplay: boolean;
  } | null>(null);
  private readonly playback = inject(PlaybackService);
  /** Saved positions of this book (API and local copy merged), loaded with the page. */
  private readonly positions = signal<Map<string, SavedPosition>>(new Map());
  private positionsFor = '';
  protected readonly sampleVoice = signal<string | null>(null);
  private sample?: HTMLAudioElement;

  // Narration jobs (live through /api/events).
  private readonly jobsApi = inject(JobsService);
  protected readonly activeJob = computed(() => {
    const slug = this.data()?.book.slug;
    return this.jobsApi.jobs().find((j) => j.book === slug && (j.status === 'queued' || j.status === 'running')) ?? null;
  });
  /** Selected chapters that have text and no audio yet. */
  protected readonly toNarrate = computed(() =>
    this.selectedChapters().filter((c) => c.hasText && !c.audioUrl),
  );
  protected readonly selectedChapters = computed(() =>
    (this.data()?.chapters ?? []).filter((c) => this.selected().has(c.number)),
  );
  /** Selected chapters the extract button would work on. */
  protected readonly toExtract = computed(() =>
    this.selectedChapters().filter((c) => this.overwrite() || !c.hasText),
  );
  /** Why a button of the selection bar cannot run now (skill ux-accessibility: never a dead button). */
  protected readonly extractReason = computed(() =>
    this.selected().size > 0 && this.toExtract().length === 0 ? this.text.reasonAllHaveText : '',
  );
  protected readonly generateReason = computed(() => {
    const chosen = this.selectedChapters();
    if (chosen.length === 0) {
      return '';
    }
    if (this.activeJob()) {
      return this.text.reasonJobRunning;
    }
    if (!chosen.some((c) => c.hasText)) {
      return this.text.reasonNoText;
    }
    return this.toNarrate().length === 0 ? this.text.reasonAllHaveAudio : '';
  });
  protected readonly voiceName = computed(() => this.voices.find((v) => v.id === this.voice())?.name ?? this.voice());

  // Delete with confirmation (spec 025).
  protected readonly confirm = signal<{ what: 'audio' | 'text'; chapter: number; label: string } | null>(null);
  protected readonly deleting = signal(false);

  // Review text size, remembered on this computer.
  protected readonly textSize = signal(readTextSize());
  protected readonly starting = signal(false);
  private readonly seenStatus = new Map<number, Job['status']>();

  constructor() {
    inject(DestroyRef).onDestroy(() => this.sample?.pause());
    this.jobsApi.connect();
    effect(() => {
      if (this.data()) {
        untracked(() => {
          this.restoreLast();
          this.loadVoice();
        });
      }
    });
    // Tell the listener when a job of this book ends, and reload the chapters to show the new audio.
    effect(() => {
      const slug = this.data()?.book.slug;
      const jobs = this.jobsApi.jobs().filter((j) => j.book === slug);
      untracked(() => {
        for (const job of jobs) {
          const before = this.seenStatus.get(job.id);
          this.seenStatus.set(job.id, job.status);
          if (before === undefined || before === job.status) {
            continue;
          }
          if (job.status === 'done') {
            this.toasts.show('success', job.kind === 'check' ? STRINGS.jobs.checkDone : STRINGS.jobs.done);
            this.reload.update((n) => n + 1);
          } else if (job.status === 'failed') {
            this.toasts.show('error', job.kind === 'check' ? STRINGS.jobs.checkFailed(job.error) : STRINGS.jobs.failed(job.error));
            this.reload.update((n) => n + 1);
          } else if (job.status === 'cancelled') {
            this.toasts.show('warning', job.kind === 'check' ? STRINGS.jobs.checkCancelled : STRINGS.jobs.cancelled);
            this.reload.update((n) => n + 1);
          }
        }
      });
    });
  }

  protected generate(): void {
    const d = this.data();
    const chapters = this.toNarrate().map((c) => c.number);
    if (!d || this.starting()) {
      return;
    }
    if (chapters.length === 0) {
      this.toasts.show('warning', STRINGS.jobs.nothingToNarrate);
      return;
    }
    this.starting.set(true);
    this.jobsApi.narrate(d.book.slug, chapters, this.voice(), this.speed()).subscribe({
      next: (job) => {
        this.starting.set(false);
        this.seenStatus.set(job.id, job.status);
        this.jobsApi.upsert(job);
        this.selected.set(new Set());
        this.toasts.show('success', STRINGS.jobs.queued(chapters.length));
      },
      error: () => {
        this.starting.set(false);
        this.toasts.show('error', STRINGS.jobs.createFailed);
      },
    });
  }

  protected cancelJob(id: number): void {
    this.jobsApi.cancel(id).subscribe({ next: (job) => this.jobsApi.upsert(job) });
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

  protected readonly reviewing = signal(false);

  protected statusClass(c: Chapter): string {
    if (!c.hasText) {
      return 's-none';
    }
    return c.review === 'reviewed' ? 's-reviewed' : c.review === 'changed' ? 's-changed' : 's-extracted';
  }

  protected statusText(c: Chapter): string {
    if (!c.hasText) {
      return this.text.textNo;
    }
    return c.review === 'reviewed' ? this.text.reviewed : c.review === 'changed' ? this.text.reviewChanged : this.text.textYes;
  }

  protected setReviewed(chapter: Chapter, reviewed: boolean): void {
    const d = this.data();
    if (!d || this.reviewing()) {
      return;
    }
    this.reviewing.set(true);
    this.api.setReviewed(d.book.slug, chapter.number, reviewed).subscribe({
      next: () => {
        this.reviewing.set(false);
        this.toasts.show('success', reviewed ? this.text.markedReviewed : this.text.unmarkedReviewed);
        this.reload.update((n) => n + 1);
      },
      error: () => {
        this.reviewing.set(false);
        this.toasts.show('error', this.text.reviewFailed);
      },
    });
  }

  protected clearSelection(): void {
    this.selected.set(new Set());
  }

  protected askDelete(what: 'audio' | 'text', chapter: Chapter): void {
    this.confirm.set({ what, chapter: chapter.number, label: this.chapterLabel(chapter.part, chapter.chapter) });
  }

  protected confirmed(ok: boolean): void {
    const request = this.confirm();
    const d = this.data();
    this.confirm.set(null);
    if (!ok || !request || !d || this.deleting()) {
      return;
    }
    this.deleting.set(true);
    this.api.deleteChapterFile(d.book.slug, request.chapter, request.what).subscribe({
      next: () => {
        this.deleting.set(false);
        if (request.what === 'audio') {
          // The chapter and the whole book file changed: close a player that uses either.
          const now = this.playing();
          if (now && (now.file === `chapter${String(request.chapter).padStart(2, '0')}.mp3` || now.file === this.fullBook()?.name)) {
            this.playing.set(null);
          }
          this.toasts.show('success', this.text.deletedAudio);
        } else {
          this.draft.set(null);
          this.textReload.update((n) => n + 1);
          this.toasts.show('success', this.text.deletedText);
        }
        this.reload.update((n) => n + 1);
      },
      error: (err: HttpErrorResponse) => {
        this.deleting.set(false);
        this.toasts.show('error', err.status === 409 ? this.text.deleteBusy : this.text.deleteFailed);
      },
    });
  }

  protected changeTextSize(step: number): void {
    const size = Math.min(TEXT_SIZE_MAX, Math.max(TEXT_SIZE_MIN, this.textSize() + step));
    this.textSize.set(size);
    try {
      localStorage.setItem(TEXT_SIZE_KEY, String(size));
    } catch {
      // Storage can be blocked; the size still applies to this visit.
    }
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

  /** The voice and speed saved in the book, once per book (a reload after a job keeps local edits). */
  private loadVoice(): void {
    const d = this.data();
    if (!d || this.voiceFor === d.book.slug) {
      return;
    }
    this.voiceFor = d.book.slug;
    this.voice.set(d.book.voice ?? 'pm_santa');
    this.speed.set(d.book.speed ?? 1);
  }

  protected chooseVoice(voice: string): void {
    this.voice.set(voice);
    this.saveVoice();
  }

  /** Keep the choice in the book; the status line confirms it (no toast for information). */
  protected saveVoice(): void {
    const d = this.data();
    if (!d) {
      return;
    }
    this.api.saveVoice(d.book.slug, this.voice(), this.speed()).subscribe({
      next: () => this.voiceStatus.set(this.text.voiceSaved),
      error: () => {
        this.voiceStatus.set('');
        this.toasts.show('error', this.text.voiceSaveFailed);
      },
    });
  }

  /** Play opens the player under its row; pressing again on the same row closes it (spec 025 D1). */
  protected togglePlay(label: string, src: string): void {
    if (this.playing()?.src === src) {
      this.playing.set(null);
      return;
    }
    this.play(label, src);
  }

  protected isOpen(src: string | null | undefined): boolean {
    return !!src && this.playing()?.src === src;
  }

  protected play(label: string, src: string): void {
    const d = this.data();
    const file = decodeURIComponent(src.split('/').pop() ?? '');
    this.playing.set({ label, src, file, startAt: d ? this.savedAt(d.book.slug, file) : 0, autoplay: true });
  }

  /** Newest saved second for a file: the copy loaded from the API or the local one. */
  private savedAt(book: string, file: string): number {
    const remote = this.positions().get(file);
    const local = this.playback.local(book, file);
    const best = !remote ? local : !local ? remote : Date.parse(local.updatedAt) > Date.parse(remote.updatedAt) ? local : remote;
    return best?.positionSeconds ?? 0;
  }

  /** On the first load of a book, bring back the last played file, paused at its position. */
  private restoreLast(): void {
    const d = this.data();
    if (!d || this.positionsFor === d.book.slug) {
      return;
    }
    this.positionsFor = d.book.slug;
    this.playback.load(d.book.slug).subscribe((saved) => {
      this.positions.set(new Map(saved.map((p) => [p.file, p])));
      if (this.playing()) {
        return;
      }
      for (const p of saved) {
        const chapter = d.chapters.find((c) => c.audioUrl?.endsWith(`/${p.file}`));
        const book = this.fullBook();
        const label = chapter ? this.chapterLabel(chapter.part, chapter.chapter) : book?.name === p.file ? d.book.title : null;
        const src = chapter?.audioUrl ?? (book?.name === p.file ? book.url : null);
        if (label && src) {
          this.playing.set({ label, src, file: p.file, startAt: p.positionSeconds, autoplay: false });
          return;
        }
      }
    });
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

const TEXT_SIZE_KEY = 'audiobooks.reviewTextSize';
const TEXT_SIZE_MIN = 16;
const TEXT_SIZE_MAX = 28;
const TEXT_SIZE_DEFAULT = 18;

function readTextSize(): number {
  try {
    const saved = Number(localStorage.getItem(TEXT_SIZE_KEY));
    return saved >= TEXT_SIZE_MIN && saved <= TEXT_SIZE_MAX ? saved : TEXT_SIZE_DEFAULT;
  } catch {
    return TEXT_SIZE_DEFAULT;
  }
}
