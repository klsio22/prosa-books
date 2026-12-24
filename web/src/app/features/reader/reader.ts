import { HttpErrorResponse } from '@angular/common/http';
import {
  Component,
  DestroyRef,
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
import { AudioFile, Book, BooksService, Chapter, TimedSentence } from '../../core/books.service';
import { JobsService } from '../../core/jobs.service';
import { ReadingPlace, ReadingPlaceService } from '../../core/reading-place.service';
import { PlaybackService, SavedPosition } from '../../core/playback.service';
import { ToastService } from '../../core/toast.service';
import { ThemeService } from '../../core/theme.service';
import { BackLink } from '../../shared/back-link';
import { Button } from '../../shared/button';
import { ChoiceGroup, ChoiceOption } from '../../shared/choice-group';
import { JobBar } from '../../shared/job-bar';
import { Menu } from '../../shared/menu';
import { SidePanel } from '../../shared/side-panel';
import { StatusPill } from '../../shared/status-pill';
import { Stepper } from '../../shared/stepper';
import { ResumePlayback } from '../../shared/resume-playback.directive';
import { ThemeToggle } from '../../shared/theme-toggle';
import { TextSize } from '../../shared/text-size';
import { STRINGS } from '../../strings';
import { KIND_LABEL, VOICES, chapterLabel, formatSeconds, partLabel } from '../book/format';
import { Pt, clampCorner, ease, foldAt, landing, polygon } from './page-curl';

interface Loaded {
  status: 'ready';
  book: Book;
  chapters: Chapter[];
  files: AudioFile[];
  lastPlace: ReadingPlace | null;
  positions: SavedPosition[];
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

/** One page turn in progress (spec 027 D6): copies of the two spreads drawn over the book. */
interface Turn {
  from: number;
  to: number;
  /** Page width and height of the paper, in pixels. */
  width: number;
  height: number;
  corner: Pt;
  point: Pt;
  frame: number;
  /** Where the running animation ends: true turns the page, false lays it back. */
  completing: boolean;
  drag?: { x: number; y: number; moved: boolean };
  layers: { under: HTMLElement; front: HTMLElement; back: HTMLElement; backShade: HTMLElement };
}
const TURN_MS = 650;

/**
 * Reader page (spec 027): the chapter as a book in the middle of the screen (two pages on a
 * wide screen, one vertical page on a phone), with the tools in menus and panels around it.
 */
@Component({
  selector: 'app-reader',
  imports: [
    RouterLink,
    BackLink,
    Button,
    ChoiceGroup,
    Stepper,
    JobBar,
    Menu,
    SidePanel,
    StatusPill,
    ResumePlayback,
    ThemeToggle,
    TextSize,
    NgTemplateOutlet,
  ],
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
  private readonly places = inject(ReadingPlaceService);
  private readonly playback = inject(PlaybackService);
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
          // Where the reader stopped (database, or the local copy): chapter and paragraph.
          lastPlace: this.places.load(slug),
          // Where each audio file stopped (spec 023: database and local copy merged).
          positions: this.playback.load(slug),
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

  // Current chapter: the one picked now, else the last one opened, else the first one with text.
  private readonly chosen = signal<number | null>(null);
  protected readonly chapter = computed(() => {
    const list = this.data()?.chapters ?? [];
    const wanted = this.chosen() ?? this.data()?.lastPlace?.chapter ?? null;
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

  // Read along (spec 027): sentence times that Whisper found in this chapter's audio.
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
  /** Time of the open player, null until it says where it is (opening it starts with none). */
  protected readonly audioTime = signal<number | null>(null);
  /** Index of the sentence being read, -1 before the first one or without timing. */
  protected readonly nowReading = computed(() => {
    const list = this.timing();
    const t = this.audioTime();
    if (!list || !this.listening() || t === null) {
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
  private readonly curlLayer = viewChild<ElementRef<HTMLElement>>('curl');
  private turning: Turn | null = null;
  /** A corner tap or drag also ends in a click: do not play the sentence under it. */
  private turnedByPointer = false;
  protected readonly spread = signal(0);
  protected readonly spreads = signal(1);
  protected readonly wide = signal(matchMedia('(min-width: 64rem)').matches);

  // "Aa" menu.
  protected readonly prefs = signal<ReadingPrefs>(readPrefs());
  protected readonly sizeMin = SIZE_MIN;
  protected readonly sizeMax = SIZE_MAX;
  protected readonly fontOptions: readonly ChoiceOption<boolean>[] = [
    { value: true, label: this.text.serif },
    { value: false, label: this.text.sans },
  ];
  protected readonly spacingOptions: readonly ChoiceOption<number>[] = [
    { value: 1.4, label: this.text.tight },
    { value: 1.6, label: this.text.normal },
    { value: 1.9, label: this.text.loose },
  ];
  protected readonly paperOptions: readonly ChoiceOption<Paper>[] = (['auto', 'light', 'sepia', 'dark'] as const).map(
    (paper) => ({ value: paper, label: this.paperLabel(paper) }),
  );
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
  /** The chapters button and its window rise above the job bar, which sits on top of the dock. */
  protected readonly lift = computed(() => (this.activeJob() ? '4.75rem' : '0rem'));

  protected readonly activeJob = computed(() => {
    const slug = this.data()?.book.slug;
    return this.jobsApi.jobs().find((j) => j.book === slug && (j.status === 'queued' || j.status === 'running')) ?? null;
  });
  protected readonly busy = signal(false);

  // Read along timing is offered only when a Whisper model is downloaded (spec 020).
  protected readonly canTime = toSignal(
    this.api.whisperModels().pipe(
      map((models) => models.some((m) => m.ready)),
      catchError(() => of(false)),
    ),
    { initialValue: false },
  );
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
    // When a job of this book ends: say so, and load the chapters again (new audio or timing).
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
            this.toasts.show('success', check ? STRINGS.jobs.timingDone : STRINGS.jobs.done);
          } else if (job.status === 'failed') {
            this.toasts.show('error', check ? STRINGS.jobs.timingFailed(job.error) : STRINGS.jobs.failed(job.error));
          } else if (job.status === 'cancelled') {
            this.toasts.show('warning', check ? STRINGS.jobs.timingCancelled : STRINGS.jobs.cancelled);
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
    // A new chapter, text or reading setting: measure the pages again. A new chapter starts at
    // the top, or at the saved paragraph the first time the saved chapter opens; a new font size
    // or window keeps the paragraph that was on screen.
    afterRenderEffect(() => {
      const list = this.paragraphs();
      const c = this.chapter();
      this.prefs();
      this.wide();
      untracked(() => {
        if (list?.length && c && c.number !== this.shownChapter) {
          this.shownChapter = c.number;
          const saved = this.data()?.lastPlace;
          this.paragraphAt = !this.restored && saved?.chapter === c.number ? saved.paragraph : 0;
          this.restored = true;
        }
        this.measure(true);
      });
    });
    // Remember the paragraph on screen: after each page turn, and after scrolling on a phone.
    effect(() => {
      this.spread();
      untracked(() => this.trackParagraph());
    });
    let scrollTimer: ReturnType<typeof setTimeout> | undefined;
    const onScroll = () => {
      clearTimeout(scrollTimer);
      scrollTimer = setTimeout(() => this.trackParagraph(), 250);
    };
    window.addEventListener('scroll', onScroll, { passive: true });
    inject(DestroyRef).onDestroy(() => {
      clearTimeout(scrollTimer);
      window.removeEventListener('scroll', onScroll);
    });
  }

  /** Chapter whose paragraphs are on screen, and the paragraph (from 0) at the top of it. */
  private shownChapter: number | null = null;
  private paragraphAt = 0;
  /** The saved place is used once, when the reader opens. */
  private restored = false;

  private paragraphEls(): HTMLElement[] {
    const flow = this.flow()?.nativeElement;
    return flow ? Array.from(flow.querySelectorAll<HTMLElement>(':scope > p')) : [];
  }

  /** Find the paragraph at the top of the screen and save it with the chapter when it changes. */
  private trackParagraph(): void {
    const flow = this.flow()?.nativeElement;
    const d = this.data();
    const c = this.chapter();
    if (!flow || !d || !c || c.number !== this.shownChapter || this.turning) {
      return;
    }
    const list = this.paragraphEls();
    let found: number;
    if (this.wide()) {
      // The first paragraph that starts on this spread, else the one that runs through it.
      const box = flow.getBoundingClientRect();
      found = list.findIndex((p) => {
        const first = p.getClientRects()[0];
        return !!first && first.left >= box.left - 1 && first.left < box.right;
      });
      if (found < 0) {
        found = list.findIndex((p) => Array.from(p.getClientRects()).some((r) => r.right > box.left && r.left < box.right));
      }
    } else {
      // Below the reader's top bar.
      const top = (document.querySelector('app-reader .bar')?.getBoundingClientRect().bottom ?? 0) + 8;
      found = list.findIndex((p) => p.getBoundingClientRect().bottom > top);
    }
    if (found >= 0 && found !== this.paragraphAt) {
      this.paragraphAt = found;
      this.places.save(d.book.slug, c.number, found);
    }
  }

  /** Spread that holds the start of a paragraph (wide screens). */
  private spreadOf(index: number, step: number): number {
    const p = this.paragraphEls()[index];
    return p ? Math.max(0, Math.floor((p.offsetLeft + 1) / step)) : 0;
  }

  /** Phone: scroll the window so the paragraph sits just under the top bar. */
  private scrollToParagraph(index: number): void {
    const p = this.paragraphEls()[index];
    if (!p || index === 0) {
      return;
    }
    const bar = document.querySelector('app-reader .bar')?.getBoundingClientRect().bottom ?? 0;
    window.scrollTo({ top: window.scrollY + p.getBoundingClientRect().top - bar - 8, behavior: 'instant' });
  }

  @HostListener('window:resize')
  protected onResize(): void {
    this.finishTurn();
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
    this.finishTurn();
    const el = this.flow()?.nativeElement;
    if (!el || !this.wide()) {
      this.spreads.set(1);
      this.spread.set(0);
      if (el && reset) {
        this.scrollToParagraph(this.paragraphAt);
      }
      return;
    }
    const step = el.clientWidth + this.gap(el);
    const total = Math.max(1, Math.round((el.scrollWidth + this.gap(el)) / step));
    this.spreads.set(total);
    const target = Math.min(reset ? this.spreadOf(this.paragraphAt, step) : this.spread(), total - 1);
    this.spread.set(target);
    el.scrollTo({ left: target * step, behavior: 'instant' });
  }

  private gap(el: HTMLElement): number {
    return parseFloat(getComputedStyle(el).columnGap) || 0;
  }

  protected turn(step: number): void {
    if (this.wide()) {
      this.goToSpread(this.spread() + step);
    }
  }

  /** Show a spread, turning the page with the curl unless the reader asked for less motion. */
  private goToSpread(target: number): void {
    const el = this.flow()?.nativeElement;
    this.finishTurn();
    const next = Math.min(this.spreads() - 1, Math.max(0, target));
    if (!el || next === this.spread()) {
      return;
    }
    if (this.motion() === 'instant' || !this.startTurn(next, false)) {
      this.spread.set(next);
      el.scrollTo({ left: next * this.stepOf(el), behavior: 'instant' });
      return;
    }
    this.animateTurn(landing(this.turning!.corner, this.turning!.width), TURN_MS, true);
  }

  private stepOf(el: HTMLElement): number {
    return el.clientWidth + this.gap(el);
  }

  /**
   * Begin a turn to spread `to`: the book itself jumps to the target spread at once, and a copy of
   * the spread being left (front) and of the target (back of the leaf) are drawn over it.
   */
  private startTurn(to: number, top: boolean): boolean {
    const flow = this.flow()?.nativeElement;
    const curl = this.curlLayer()?.nativeElement;
    const paper = curl?.parentElement;
    if (!flow || !curl || !paper || paper.clientWidth === 0) {
      return false;
    }
    const [under, front, back, backShade] = Array.from(curl.children) as HTMLElement[];
    const from = this.spread();
    const width = paper.clientWidth / 2;
    const height = paper.clientHeight;
    const corner = { x: to > from ? 2 * width : 0, y: top ? 0 : height };
    const step = this.stepOf(flow);
    curl.hidden = false;
    front.replaceChildren(copyOf(flow));
    back.replaceChildren(copyOf(flow));
    (front.firstElementChild as HTMLElement).scrollLeft = from * step;
    (back.firstElementChild as HTMLElement).scrollLeft = to * step;
    this.spread.set(to);
    flow.scrollTo({ left: to * step, behavior: 'instant' });
    this.turning = {
      from,
      to,
      width,
      height,
      corner,
      point: corner,
      frame: 0,
      completing: true,
      layers: { under, front, back, backShade },
    };
    this.drawTurn();
    return true;
  }

  private drawTurn(): void {
    const run = this.turning;
    if (!run) {
      return;
    }
    const { under, front, back, backShade } = run.layers;
    const curl = foldAt(run.width, run.height, run.corner, run.point);
    for (const layer of [under, back, backShade]) {
      layer.style.visibility = curl ? 'visible' : 'hidden';
    }
    if (!curl) {
      front.style.clipPath = 'none';
      return;
    }
    const r = curl.reach;
    front.style.clipPath = polygon(curl.front);
    back.style.clipPath = polygon(curl.back);
    back.style.transform = `matrix(${curl.matrix.map((v) => v.toFixed(4)).join(', ')})`;
    backShade.style.clipPath = polygon(curl.backArea);
    backShade.style.background = `linear-gradient(${curl.backShade.angle}deg, rgb(0 0 0 / 0.2) ${curl.backShade.at}px, rgb(0 0 0 / 0.05) ${curl.backShade.at + r * 0.3}px, rgb(255 255 255 / 0.06) ${curl.backShade.at + r * 0.6}px, transparent ${curl.backShade.at + r}px)`;
    under.style.clipPath = polygon(curl.uncovered);
    under.style.background = `linear-gradient(${curl.underShade.angle}deg, rgb(0 0 0 / 0.3) ${curl.underShade.at}px, transparent ${curl.underShade.at + Math.min(r, 90)}px)`;
  }

  /** Move the lifted corner to `target`; an automatic turn from the flat page arcs a little. */
  private animateTurn(target: Pt, ms: number, completing: boolean): void {
    const run = this.turning;
    if (!run) {
      return;
    }
    cancelAnimationFrame(run.frame);
    run.completing = completing;
    const start = { ...run.point };
    const flat = Math.hypot(start.x - run.corner.x, start.y - run.corner.y) < 1;
    const lift = flat && completing ? run.height * 0.12 * (run.corner.y === 0 ? 1 : -1) : 0;
    const began = performance.now();
    const frame = (now: number) => {
      const t = Math.min(1, (now - began) / ms);
      const e = ease(t);
      const p = {
        x: start.x + (target.x - start.x) * e,
        y: start.y + (target.y - start.y) * e + lift * Math.sin(Math.PI * e),
      };
      run.point = clampCorner(p, run.corner, run.width, run.height);
      this.drawTurn();
      if (t < 1) {
        run.frame = requestAnimationFrame(frame);
      } else {
        this.endTurn(completing);
      }
    };
    run.frame = requestAnimationFrame(frame);
  }

  /** Take the copies away; a turn laid back puts the book on the spread it started from. */
  private endTurn(completed: boolean, track = true): void {
    const run = this.turning;
    const curl = this.curlLayer()?.nativeElement;
    if (!run) {
      return;
    }
    cancelAnimationFrame(run.frame);
    this.turning = null;
    if (!completed) {
      const flow = this.flow()?.nativeElement;
      this.spread.set(run.from);
      flow?.scrollTo({ left: run.from * this.stepOf(flow), behavior: 'instant' });
    }
    for (const layer of Object.values(run.layers)) {
      layer.replaceChildren();
      layer.removeAttribute('style');
    }
    if (curl) {
      curl.hidden = true;
    }
    if (track) {
      this.trackParagraph();
    }
  }

  /** End a running turn at once, where it was going (a new turn, a resize or new text). */
  private finishTurn(): void {
    const run = this.turning;
    if (run) {
      // Not tracked here: the layout may be changing (resize, new text); measure() follows.
      this.endTurn(run.drag ? false : run.completing, false);
    }
  }

  /** The outer corner under the pointer, if a page can be turned from there. */
  private cornerAt(paper: HTMLElement, event: PointerEvent): { forward: boolean; top: boolean } | null {
    const box = paper.getBoundingClientRect();
    const x = event.clientX - box.left;
    const y = event.clientY - box.top;
    const edge = Math.min(box.width * 0.11, 160);
    const band = Math.min(box.height * 0.22, 200);
    const forward = x > box.width - edge;
    if (!forward && x > edge) {
      return null;
    }
    if (y > band && y < box.height - band) {
      return null;
    }
    const to = this.spread() + (forward ? 1 : -1);
    return to >= 0 && to < this.spreads() ? { forward, top: y <= band } : null;
  }

  /** Lift a page by its corner with the mouse or a finger (or tap the corner to turn it). */
  protected dragStart(event: PointerEvent): void {
    const paper = event.currentTarget as HTMLElement;
    if (!this.wide() || event.button !== 0 || this.motion() === 'instant') {
      return;
    }
    const zone = this.cornerAt(paper, event);
    if (!zone) {
      return;
    }
    this.finishTurn();
    if (!this.startTurn(this.spread() + (zone.forward ? 1 : -1), zone.top)) {
      return;
    }
    event.preventDefault();
    this.turning!.drag = { x: event.clientX, y: event.clientY, moved: false };
    paper.setPointerCapture?.(event.pointerId);
  }

  protected dragMove(event: PointerEvent): void {
    const run = this.turning;
    const paper = event.currentTarget as HTMLElement;
    if (!run?.drag) {
      if (!this.turning && this.wide()) {
        paper.style.cursor = this.cornerAt(paper, event) ? 'grab' : '';
      }
      return;
    }
    const dx = event.clientX - run.drag.x;
    const dy = event.clientY - run.drag.y;
    run.drag.moved ||= Math.hypot(dx, dy) > 4;
    run.point = clampCorner({ x: run.corner.x + dx, y: run.corner.y + dy }, run.corner, run.width, run.height);
    this.drawTurn();
  }

  /** Past the spine the page turns; before it, it lays back. A tap turns it. */
  protected dragEnd(event: PointerEvent): void {
    const run = this.turning;
    if (!run?.drag) {
      return;
    }
    const { moved } = run.drag;
    run.drag = undefined;
    this.turnedByPointer = true;
    setTimeout(() => (this.turnedByPointer = false));
    const forward = run.to > run.from;
    const past = forward ? run.point.x < run.width : run.point.x > run.width;
    const done = event.type !== 'pointercancel' && (!moved || past);
    if (done) {
      this.animateTurn(landing(run.corner, run.width), moved ? 380 : TURN_MS, true);
    } else {
      this.animateTurn(run.corner, 280, false);
    }
  }

  protected openChapter(c: Chapter, panel?: SidePanel): void {
    this.chosen.set(c.number);
    const d = this.data();
    if (d) {
      this.places.save(d.book.slug, c.number, 0);
    }
    this.setListening(false);
    panel?.close();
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
    const audio = event.target as HTMLAudioElement;
    // Until the player has jumped to the saved second (or a clicked sentence), it reports 0 for a
    // moment: following that would turn to the first page and back again.
    if (!this.settledPlayers.has(audio) || audio.seeking) {
      return;
    }
    this.audioTime.set(audio.currentTime);
  }

  /** Open or close the chapter player; a new player has no time until it reports one. */
  protected setListening(on: boolean): void {
    this.audioTime.set(null);
    this.listening.set(on);
  }

  /** Players that already jumped to where they should start. */
  private readonly settledPlayers = new WeakSet<HTMLAudioElement>();

  /** Clicking a sentence plays the chapter from it (when the chapter has timing). */
  protected playSentence(index: number): void {
    const s = this.timing()?.[index];
    if (s && !this.turnedByPointer) {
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
    const spread = Math.floor((el.offsetLeft + 1) / this.stepOf(flow));
    if (spread !== this.spread() && spread >= 0 && spread < this.spreads()) {
      this.goToSpread(spread);
    }
  }

  private motion(): ScrollBehavior {
    return matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth';
  }

  /** Ask Whisper for the sentence times of this chapter (read along). */
  protected prepareTiming(c: Chapter): void {
    const d = this.data();
    if (!d || this.busy() || this.activeJob()) {
      return;
    }
    this.busy.set(true);
    this.jobsApi.timing(d.book.slug, [c.number]).subscribe({
      next: (job) => {
        this.busy.set(false);
        this.jobsApi.upsert(job);
        this.toasts.show('success', this.text.prepareQueued);
      },
      error: () => {
        this.busy.set(false);
        this.toasts.show('error', STRINGS.jobs.createFailed);
      },
    });
  }

  /** Start the chapter over, past the saved position (applied after the player restores it). */
  protected playFromStart(): void {
    this.pendingSeek = 0;
    this.setListening(true);
  }

  /** Play the chapter from a little before a point in the audio. */
  protected listenAt(seconds: number): void {
    const at = Math.max(0, seconds - 1.5);
    const audio = this.player()?.nativeElement;
    if (this.listening() && audio) {
      audio.currentTime = at;
      void audio.play?.()?.catch?.(() => undefined);
      return;
    }
    this.pendingSeek = at;
    this.setListening(true);
  }

  protected applySeek(event: Event): void {
    const audio = event.target as HTMLAudioElement;
    const at = this.pendingSeek;
    this.pendingSeek = null;
    // After the resume directive restored the saved position (in the same event).
    setTimeout(() => {
      if (at !== null) {
        audio.currentTime = at;
      }
      this.settledPlayers.add(audio);
    });
  }

  protected cancelJob(id: number): void {
    this.jobsApi.cancel(id).subscribe({ next: (job) => this.jobsApi.upsert(job) });
  }

  /** Chapters that match the search box (part and chapter label, case and accents ignored). */
  protected visible(list: Chapter[]): Chapter[] {
    const wanted = plain(this.filter().trim());
    return wanted ? list.filter((c) => plain(chapterLabel(c.part, c.chapter, c.title)).includes(wanted)) : list;
  }

  /**
   * Second where this chapter's audio stopped (spec 023), 0 when never played: the newer of the
   * copy loaded with the book and the local copy, which the player keeps updating while it plays.
   */
  protected resumeAt(c: Chapter): number {
    const d = this.data();
    if (!d || !c.audioUrl) {
      return 0;
    }
    const file = this.fileOf(c.audioUrl);
    const remote = d.positions.find((p) => p.file === file) ?? null;
    const local = this.playback.local(d.book.slug, file);
    const newer = !remote ? local : !local ? remote : Date.parse(local.updatedAt) > Date.parse(remote.updatedAt) ? local : remote;
    return newer?.positionSeconds ?? 0;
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

/** A copy of the page text for the turn layers: not focusable, not announced. */
function copyOf(flow: HTMLElement): HTMLElement {
  const copy = flow.cloneNode(true) as HTMLElement;
  copy.removeAttribute('tabindex');
  copy.querySelectorAll('[aria-current]').forEach((el) => el.removeAttribute('aria-current'));
  return copy;
}

function plain(text: string): string {
  return text.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
}
