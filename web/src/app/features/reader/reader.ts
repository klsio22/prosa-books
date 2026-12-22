import { HttpErrorResponse } from '@angular/common/http';
import {
  Component,
  ElementRef,
  HostListener,
  afterRenderEffect,
  computed,
  effect,
  inject,
  signal,
  untracked,
  viewChild,
} from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { NgTemplateOutlet } from '@angular/common';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { catchError, combineLatest, forkJoin, map, of, startWith, switchMap } from 'rxjs';
import { toObservable } from '@angular/core/rxjs-interop';
import { AudioFile, Book, BooksService, Chapter, CheckIssue, CheckReport, TimedSentence } from '../../core/books.service';
import { JobsService, WhisperSize } from '../../core/jobs.service';
import { ToastService } from '../../core/toast.service';
import { ThemeService } from '../../core/theme.service';
import { JobBar } from '../../shared/job-bar';
import { ResumePlayback } from '../../shared/resume-playback.directive';
import { ThemeToggle } from '../../shared/theme-toggle';
import { STRINGS } from '../../strings';
import { KIND_LABEL, VOICES, chapterLabel, formatSeconds, partLabel } from '../book/format';

interface Loaded {
  status: 'ready';
  book: Book;
  chapters: Chapter[];
  files: AudioFile[];
}
type State = { status: 'loading' } | { status: 'notFound' } | { status: 'error' } | Loaded;

/** Reading settings of the "Aa" menu, kept on this computer. */
type Paper = 'auto' | 'light' | 'sepia' | 'dark';
interface ReadingPrefs {
  size: number;
  serif: boolean;
  spacing: number;
  paper: Paper;
}
const PREFS_KEY = 'audiobooks.readerPrefs';
const DEFAULT_PREFS: ReadingPrefs = { size: 20, serif: true, spacing: 1.6, paper: 'auto' };
const SIZE_MIN = 16;
const SIZE_MAX = 32;

/**
 * Reader page (spec 027): the chapter as a book in the middle of the screen (two pages on a
 * wide screen, one vertical page on a phone), with the tools in menus and panels around it.
 */
@Component({
  selector: 'app-reader',
  imports: [RouterLink, JobBar, ResumePlayback, ThemeToggle, NgTemplateOutlet],
  templateUrl: './reader.html',
  styleUrl: './reader.css',
})
export class Reader {
  protected readonly text = STRINGS.reader;
  protected readonly bookText = STRINGS.book;
  protected readonly common = STRINGS.common;
  protected readonly voices = VOICES;
  protected readonly kindLabel = KIND_LABEL;
  protected readonly chapterLabel = chapterLabel;
  protected readonly partLabel = partLabel;
  protected readonly formatSeconds = formatSeconds;
  protected readonly Math = Math;
  protected readonly filter = signal('');

  private readonly api = inject(BooksService);
  private readonly jobsApi = inject(JobsService);
  private readonly toasts = inject(ToastService);
  private readonly reload = signal(0);

  protected readonly state = toSignal(
    combineLatest([
      inject(ActivatedRoute).paramMap.pipe(map((p) => p.get('slug') ?? '')),
      toObservable(this.reload),
    ]).pipe(
      switchMap(([slug], index) =>
        forkJoin({
          book: this.api.get(slug),
          chapters: this.api.chapters(slug),
          files: this.api.audio(slug).pipe(catchError(() => of<AudioFile[]>([]))),
        }).pipe(
          map((d): State => ({ status: 'ready', ...d })),
          catchError((err: HttpErrorResponse) =>
            of<State>({ status: err.status === 404 || err.status === 422 ? 'notFound' : 'error' }),
          ),
          (source) => (index === 0 ? source.pipe(startWith<State>({ status: 'loading' })) : source),
        ),
      ),
    ),
    { initialValue: { status: 'loading' } as State },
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

  // Current chapter: the first one with text, until the reader picks another.
  private readonly chosen = signal<number | null>(null);
  protected readonly chapter = computed(() => {
    const list = this.data()?.chapters ?? [];
    const wanted = this.chosen();
    return list.find((c) => c.number === wanted) ?? list.find((c) => c.hasText) ?? list[0] ?? null;
  });
  private readonly textReload = signal(0);
  protected readonly paragraphs = toSignal(
    combineLatest([toObservable(this.chapter), toObservable(this.textReload)]).pipe(
      switchMap(([c]) => {
        const d = this.data();
        if (!c || !d || !c.hasText) {
          return of<string[] | null>([]);
        }
        return this.api.text(d.book.slug, c.number).pipe(
          map((t) => t.text.split('\n').filter((line) => line.trim())),
          catchError(() => of<string[]>([])),
          startWith<string[] | null>(null),
        );
      }),
    ),
    { initialValue: null as string[] | null },
  );

  // Read along (spec 027): sentence times from the Whisper check of this chapter's audio.
  protected readonly timing = toSignal(
    combineLatest([toObservable(this.chapter), toObservable(this.reload)]).pipe(
      switchMap(([c]) => {
        const d = this.data();
        if (!c || !d || !c.hasTiming) {
          return of<TimedSentence[] | null>(null);
        }
        return this.api.timing(d.book.slug, c.number).pipe(
          map((t) => (t.sentences?.length ? t.sentences : null)),
          catchError(() => of(null)),
        );
      }),
    ),
    { initialValue: null as TimedSentence[] | null },
  );
  /** The timed sentences grouped back into paragraphs, with their index for highlighting. */
  protected readonly timedParagraphs = computed(() => {
    const list = this.timing();
    if (!list) {
      return null;
    }
    const groups: { p: number; sentences: { i: number; text: string }[] }[] = [];
    list.forEach((s, i) => {
      const last = groups.at(-1);
      if (last && last.p === s.p) {
        last.sentences.push({ i, text: s.text });
      } else {
        groups.push({ p: s.p, sentences: [{ i, text: s.text }] });
      }
    });
    return groups;
  });
  protected readonly follow = signal(true);
  protected readonly audioTime = signal(0);
  /** Index of the sentence being read, -1 before the first one or without timing. */
  protected readonly nowReading = computed(() => {
    const list = this.timing();
    const t = this.audioTime();
    if (!list || !this.listening()) {
      return -1;
    }
    let lo = 0;
    let hi = list.length - 1;
    let found = -1;
    while (lo <= hi) {
      const mid = (lo + hi) >> 1;
      if (list[mid].start <= t) {
        found = mid;
        lo = mid + 1;
      } else {
        hi = mid - 1;
      }
    }
    return found;
  });

  // Pages of the open chapter (two per spread on a wide screen).
  private readonly flow = viewChild<ElementRef<HTMLElement>>('flow');
  protected readonly spread = signal(0);
  protected readonly spreads = signal(1);
  protected readonly wide = signal(matchMedia('(min-width: 64rem)').matches);

  // "Aa" menu.
  protected readonly prefs = signal<ReadingPrefs>(readPrefs());
  protected readonly papers: Paper[] = ['auto', 'light', 'sepia', 'dark'];
  private readonly themes = inject(ThemeService);
  private readonly systemDark = signal(matchMedia('(prefers-color-scheme: dark)').matches);
  /** Page color: "auto" follows the app theme, so the dark theme gets a dark page. */
  protected readonly paperTone = computed(() => {
    const paper = this.prefs().paper;
    if (paper !== 'auto') {
      return paper;
    }
    const theme = this.themes.theme();
    return theme === 'dark' || (theme === 'system' && this.systemDark()) ? 'dark' : 'light';
  });

  // Voice (saved in the book, spec 019 T2) and audio.
  protected readonly voice = signal('pm_santa');
  protected readonly speed = signal(1);
  private voiceFor = '';
  protected readonly listening = signal(false);
  protected readonly activeJob = computed(() => {
    const slug = this.data()?.book.slug;
    return this.jobsApi.jobs().find((j) => j.book === slug && (j.status === 'queued' || j.status === 'running')) ?? null;
  });
  protected readonly busy = signal(false);

  // Whisper check (spec 020): the owner picks small or medium; only downloaded ones are offered.
  protected readonly whisperModels = toSignal(
    this.api.whisperModels().pipe(catchError(() => of([] as { size: WhisperSize; ready: boolean }[]))),
    { initialValue: [] as { size: WhisperSize; ready: boolean }[] },
  );
  protected readonly readyModels = computed(() => this.whisperModels().filter((m) => m.ready).map((m) => m.size));
  private readonly modelChoice = signal<WhisperSize | null>(null);
  protected readonly whisperModel = computed<WhisperSize | null>(() => {
    const ready = this.readyModels();
    const choice = this.modelChoice();
    return choice && ready.includes(choice) ? choice : ready.includes('medium') ? 'medium' : (ready[0] ?? null);
  });
  protected readonly report = signal<CheckReport | null>(null);
  private readonly player = viewChild<ElementRef<HTMLAudioElement>>('player');
  private pendingSeek: number | null = null;

  constructor() {
    this.jobsApi.connect();
    matchMedia('(prefers-color-scheme: dark)').addEventListener('change', (e) => this.systemDark.set(e.matches));
    const media = matchMedia('(min-width: 64rem)');
    media.addEventListener('change', (e) => this.wide.set(e.matches));
    effect(() => {
      const d = this.data();
      if (d && this.voiceFor !== d.book.slug) {
        this.voiceFor = d.book.slug;
        untracked(() => {
          this.voice.set(d.book.voice ?? 'pm_santa');
          this.speed.set(d.book.speed ?? 1);
        });
      }
    });
    // When a job of this book ends: say so, and load the chapters again (new audio or check results).
    const seen = new Map<number, string>();
    effect(() => {
      const slug = this.data()?.book.slug;
      const jobs = this.jobsApi.jobs().filter((j) => j.book === slug);
      untracked(() => {
        for (const job of jobs) {
          const before = seen.get(job.id);
          seen.set(job.id, job.status);
          if (before === undefined || before === job.status) {
            continue;
          }
          const check = job.kind === 'check';
          if (job.status === 'done') {
            this.toasts.show('success', check ? STRINGS.jobs.checkDone : STRINGS.jobs.done);
          } else if (job.status === 'failed') {
            this.toasts.show('error', check ? STRINGS.jobs.checkFailed(job.error) : STRINGS.jobs.failed(job.error));
          } else if (job.status === 'cancelled') {
            this.toasts.show('warning', check ? STRINGS.jobs.checkCancelled : STRINGS.jobs.cancelled);
          } else {
            continue;
          }
          this.reload.update((n) => n + 1);
        }
      });
    });
    // Read along: keep the sentence being read on screen (turn the page, or scroll on a phone).
    effect(() => {
      const index = this.nowReading();
      if (index < 0 || !this.follow()) {
        return;
      }
      untracked(() => this.showSentence(index));
    });
    // A new chapter, text or reading setting: measure the pages again and go to the first spread.
    afterRenderEffect(() => {
      this.paragraphs();
      this.prefs();
      this.wide();
      untracked(() => this.measure(true));
    });
  }

  @HostListener('window:resize')
  protected onResize(): void {
    this.measure(false);
  }

  @HostListener('document:keydown', ['$event'])
  protected onKey(event: KeyboardEvent): void {
    const target = event.target as HTMLElement | null;
    if (target && ['INPUT', 'SELECT', 'TEXTAREA'].includes(target.tagName)) {
      return;
    }
    if (event.key === 'ArrowRight') {
      this.turn(1);
    } else if (event.key === 'ArrowLeft') {
      this.turn(-1);
    }
  }

  private measure(reset: boolean): void {
    const el = this.flow()?.nativeElement;
    if (!el || !this.wide()) {
      this.spreads.set(1);
      this.spread.set(0);
      return;
    }
    const step = el.clientWidth + this.gap(el);
    const total = Math.max(1, Math.round((el.scrollWidth + this.gap(el)) / step));
    this.spreads.set(total);
    const target = reset ? 0 : Math.min(this.spread(), total - 1);
    this.spread.set(target);
    el.scrollTo({ left: target * step, behavior: 'instant' });
  }

  private gap(el: HTMLElement): number {
    return parseFloat(getComputedStyle(el).columnGap) || 0;
  }

  protected turn(step: number): void {
    const el = this.flow()?.nativeElement;
    if (!el || !this.wide()) {
      return;
    }
    const next = Math.min(this.spreads() - 1, Math.max(0, this.spread() + step));
    if (next === this.spread()) {
      return;
    }
    this.spread.set(next);
    const smooth = !matchMedia('(prefers-reduced-motion: reduce)').matches;
    el.scrollTo({ left: next * (el.clientWidth + this.gap(el)), behavior: smooth ? 'smooth' : 'instant' });
  }

  protected openChapter(c: Chapter, panel?: HTMLElement): void {
    this.chosen.set(c.number);
    this.listening.set(false);
    this.report.set(null);
    panel?.hidePopover?.();
  }

  protected paperLabel(paper: Paper): string {
    return { auto: this.text.paperAuto, light: this.text.paperLight, sepia: this.text.paperSepia, dark: this.text.paperDark }[paper];
  }

  protected setPrefs(change: Partial<ReadingPrefs>): void {
    const next = { ...this.prefs(), ...change };
    next.size = Math.min(SIZE_MAX, Math.max(SIZE_MIN, next.size));
    this.prefs.set(next);
    try {
      localStorage.setItem(PREFS_KEY, JSON.stringify(next));
    } catch {
      // Storage can be blocked; the settings still apply to this visit.
    }
  }

  protected chooseVoice(event: Event): void {
    const d = this.data();
    this.voice.set((event.target as HTMLSelectElement).value);
    if (!d) {
      return;
    }
    this.api.saveVoice(d.book.slug, this.voice(), this.speed()).subscribe({
      error: () => this.toasts.show('error', this.bookText.voiceSaveFailed),
    });
  }

  protected extract(c: Chapter): void {
    const d = this.data();
    if (!d || this.busy()) {
      return;
    }
    this.busy.set(true);
    this.api.extract(d.book.slug, [c.number], false).subscribe({
      next: (results) => {
        this.busy.set(false);
        const ok = results.some((r) => r.status === 'created' || r.status === 'replaced');
        this.toasts.show(ok ? 'success' : 'error', ok ? this.bookText.extracted(1) : this.bookText.extractFailed(String(c.number)));
        this.reload.update((n) => n + 1);
        this.textReload.update((n) => n + 1);
      },
      error: () => {
        this.busy.set(false);
        this.toasts.show('error', this.bookText.extractFailed(String(c.number)));
      },
    });
  }

  protected narrate(c: Chapter): void {
    const d = this.data();
    if (!d || this.busy() || this.activeJob()) {
      return;
    }
    this.busy.set(true);
    this.jobsApi.narrate(d.book.slug, [c.number], this.voice(), this.speed()).subscribe({
      next: (job) => {
        this.busy.set(false);
        this.jobsApi.upsert(job);
        this.toasts.show('success', STRINGS.jobs.queued(1));
      },
      error: () => {
        this.busy.set(false);
        this.toasts.show('error', STRINGS.jobs.createFailed);
      },
    });
  }

  protected onTime(event: Event): void {
    this.audioTime.set((event.target as HTMLAudioElement).currentTime);
  }

  /** Clicking a sentence plays the chapter from it (when the chapter has timing). */
  protected playSentence(index: number): void {
    const s = this.timing()?.[index];
    if (s) {
      this.listenAt(s.start + 1.5);
    }
  }

  private showSentence(index: number): void {
    const flow = this.flow()?.nativeElement;
    const el = flow?.querySelector<HTMLElement>(`[data-i="${index}"]`);
    if (!flow || !el) {
      return;
    }
    if (!this.wide()) {
      const box = el.getBoundingClientRect();
      if (box.top < 80 || box.bottom > innerHeight - 120) {
        el.scrollIntoView({ block: 'center', behavior: this.motion() });
      }
      return;
    }
    // Columns: the sentence's left edge tells which spread holds it.
    const step = flow.clientWidth + this.gap(flow);
    const spread = Math.floor((el.offsetLeft + 1) / step);
    if (spread !== this.spread() && spread >= 0 && spread < this.spreads()) {
      this.spread.set(spread);
      flow.scrollTo({ left: spread * step, behavior: this.motion() });
    }
  }

  private motion(): ScrollBehavior {
    return matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth';
  }

  protected chooseModel(event: Event): void {
    this.modelChoice.set((event.target as HTMLSelectElement).value as WhisperSize);
  }

  protected runCheck(c: Chapter): void {
    const d = this.data();
    const model = this.whisperModel();
    if (!d || !model || this.busy() || this.activeJob()) {
      return;
    }
    this.busy.set(true);
    this.jobsApi.check(d.book.slug, [c.number], model).subscribe({
      next: (job) => {
        this.busy.set(false);
        this.jobsApi.upsert(job);
        this.toasts.show('success', this.text.checkQueued);
      },
      error: () => {
        this.busy.set(false);
        this.toasts.show('error', STRINGS.jobs.createFailed);
      },
    });
  }

  /** Load the check report of the open chapter (when its panel opens). */
  protected loadReport(c: Chapter): void {
    const d = this.data();
    this.report.set(null);
    if (d && c.checkIssues !== null) {
      this.api.checkReport(d.book.slug, c.number).subscribe({ next: (r) => this.report.set(r) });
    }
  }

  protected issueLabel(issue: CheckIssue): string {
    return issue.kind === 'missing' ? this.text.issueMissing : issue.kind === 'changed' ? this.text.issueChanged : this.text.issueExtra;
  }

  /** Play the chapter from a little before a difference, to hear it. */
  protected listenAt(seconds: number): void {
    const at = Math.max(0, seconds - 1.5);
    const audio = this.player()?.nativeElement;
    if (this.listening() && audio) {
      audio.currentTime = at;
      void audio.play?.()?.catch?.(() => undefined);
      return;
    }
    this.pendingSeek = at;
    this.listening.set(true);
  }

  protected applySeek(event: Event): void {
    const audio = event.target as HTMLAudioElement;
    const at = this.pendingSeek;
    this.pendingSeek = null;
    if (at !== null) {
      // After the resume directive restored the saved position.
      setTimeout(() => (audio.currentTime = at));
    }
  }

  protected cancelJob(id: number): void {
    this.jobsApi.cancel(id).subscribe({ next: (job) => this.jobsApi.upsert(job) });
  }

  /** Chapters that match the search box (part and chapter label, case and accents ignored). */
  protected visible(list: Chapter[]): Chapter[] {
    const wanted = plain(this.filter().trim());
    return wanted ? list.filter((c) => plain(chapterLabel(c.part, c.chapter)).includes(wanted)) : list;
  }

  protected fileOf(url: string): string {
    return decodeURIComponent(url.split('/').pop() ?? '');
  }

  protected audioFailed(): void {
    this.toasts.show('error', STRINGS.common.audioError);
  }
}

function readPrefs(): ReadingPrefs {
  try {
    const saved = JSON.parse(localStorage.getItem(PREFS_KEY) ?? 'null') as Partial<ReadingPrefs> | null;
    if (saved && typeof saved.size === 'number') {
      return { ...DEFAULT_PREFS, ...saved, size: Math.min(SIZE_MAX, Math.max(SIZE_MIN, saved.size)) };
    }
  } catch {
    // Fall back to the defaults.
  }
  return DEFAULT_PREFS;
}

function plain(text: string): string {
  return text.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
}
