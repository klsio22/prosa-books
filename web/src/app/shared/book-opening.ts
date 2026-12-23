import { Component, ElementRef, Injectable, ViewEncapsulation, inject } from '@angular/core';
import { NavigationStart, Router } from '@angular/router';

/** What the bookcase knows about the book that opens or closes (spec 027 T6). */
export interface BookRequest {
  slug: string;
  /** The book on the shelf (`a.book`), turned in 3D. */
  book: HTMLElement;
  /** Cover image already loaded, or null for a plain cover with the title. */
  cover: string | null;
  title: string;
  author: string;
}

interface Box {
  x: number;
  y: number;
  w: number;
  h: number;
}

const MOVE = 450;
const FADE = 250;
const REVEAL = 350;
const WAIT = 1500;
const READER = 'app-reader article.book';
const CHROME = 'app-reader :is(.bar, .fab, .dock, .turn)';
const TURN = 28; // degrees, as the books stand on the shelf (library.css)
const SHELF_PERSPECTIVE_REM = 70;

/**
 * The book opening animation (spec 027 T6): the book leaves the shelf, grows to the middle of the
 * screen, its cover turns on the spine and a page fills the screen; then the reader opens under it.
 * Back from the reader, the page shrinks, the cover closes and the book goes back to its place.
 *
 * Not the router's View Transitions: the reader loads the chapter after the route opens, so a
 * snapshot of the new page has no book yet. This layer stays outside the router outlet instead.
 * Only visual: the links stay real links, and reduced motion or a modified click skips it.
 */
@Injectable({ providedIn: 'root' })
export class BookOpening {
  private readonly router = inject(Router);
  private layer: HTMLElement | null = null;
  private busy = false;
  private closing: { slug: string; sheet: HTMLElement; timer: ReturnType<typeof setTimeout> } | null = null;

  constructor() {
    this.router.events.subscribe((e) => {
      if (e instanceof NavigationStart) {
        this.leaving(this.router.url, e.url);
      }
    });
  }

  attach(layer: HTMLElement): void {
    this.layer = layer;
  }

  /** Slug of the book waiting to close back into the shelf, if any. */
  get pendingClose(): string | null {
    return this.closing?.slug ?? null;
  }

  /**
   * Called on a click on a book link. True when the animation takes over (the caller cancels the
   * link); false for the browser's normal behaviour (modified click, reduced motion, no support).
   * Clicks during an animation are taken and ignored.
   */
  open(event: MouseEvent, request: BookRequest): boolean {
    if (!this.intercepts(event)) {
      return false;
    }
    if (this.busy) {
      return true;
    }
    if (!this.canAnimate()) {
      return false;
    }
    this.busy = true;
    void this.runOpen(request).finally(() => (this.busy = false));
    return true;
  }

  /** The bookcase is on screen with the book that was open: close the book into its place. */
  closeInto(request: BookRequest): void {
    const closing = this.closing;
    if (!closing || closing.slug !== request.slug || this.busy) {
      return;
    }
    clearTimeout(closing.timer);
    this.closing = null;
    const rect = request.book.getBoundingClientRect();
    const visible = rect.bottom > 0 && rect.top < innerHeight && rect.right > 0 && rect.left < innerWidth;
    if (!visible) {
      this.fadeOut(closing.sheet);
      return;
    }
    this.busy = true;
    void this.runClose(request, closing.sheet).finally(() => (this.busy = false));
  }

  private intercepts(event: MouseEvent): boolean {
    const plain = event.button === 0 && !event.ctrlKey && !event.metaKey && !event.shiftKey && !event.altKey;
    return plain && !this.reduced();
  }

  private reduced(): boolean {
    return typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
  }

  private canAnimate(): boolean {
    return !!this.layer && typeof Element.prototype.animate === 'function';
  }

  private async runOpen(request: BookRequest): Promise<void> {
    const layer = this.layer as HTMLElement;
    const root = document.documentElement;
    let navigated = false;
    try {
      root.setAttribute('data-book-opening', '');
      const start = this.shelfBox(request.book);
      const end = this.centerBox();
      const sheet = this.part(layer, 'bo-sheet', end);
      sheet.style.opacity = '0';
      const book = this.bookClone(layer, request, end);
      request.book.style.visibility = 'hidden';
      // 1 and 2: from the shelf, still turned, to the middle of the screen, straight.
      await book.animate([{ transform: this.fromShelf(start, end) }, { transform: 'none' }], {
        duration: MOVE,
        easing: 'cubic-bezier(0.4, 0, 0.2, 1)',
      }).finished;
      // 3: the cover turns on the spine while the page under it grows to the whole screen.
      sheet.style.opacity = '1';
      const cover = book.querySelector('.bo-cover') as HTMLElement;
      await Promise.all([
        cover.animate([{ transform: 'rotateY(0deg)' }, { transform: 'rotateY(-160deg)' }], {
          duration: MOVE,
          easing: 'cubic-bezier(0.3, 0, 0.3, 1)',
          fill: 'forwards',
        }).finished,
        // The page grows mostly after the cover has turned.
        sheet.animate([this.rect(end), this.rect(this.screenBox())], {
          duration: MOVE,
          easing: 'cubic-bezier(0.6, 0, 0.85, 0.4)',
          fill: 'forwards',
        }).finished,
      ]);
      book.remove();
      // 4: the reader opens under the page; 5: the page fades when the book is there.
      navigated = true;
      await this.router.navigate(['/ler', request.slug]);
      await this.waitFor(READER, WAIT);
      await sheet.animate([{ opacity: 1 }, { opacity: 0 }], { duration: FADE, fill: 'forwards' }).finished;
    } catch {
      if (!navigated) {
        await this.router.navigate(['/ler', request.slug]);
      }
    } finally {
      layer.replaceChildren();
      request.book.style.visibility = '';
      this.revealChrome();
    }
  }

  /** Leaving the reader for the bookcase: a page covers the screen until the shelf is ready. */
  private leaving(from: string, to: string): void {
    const fromReader = from.startsWith('/ler/');
    const toShelf = to === '/' || to.startsWith('/?') || to.startsWith('/#');
    if (!fromReader || !toShelf || this.busy || this.reduced() || !this.canAnimate()) {
      return;
    }
    const slug = from.split(/[/?#]/)[2] ?? '';
    if (!/^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$/.test(slug)) {
      return;
    }
    const sheet = this.part(this.layer as HTMLElement, 'bo-sheet', this.screenBox());
    sheet.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 120 });
    if (this.closing) {
      clearTimeout(this.closing.timer);
      this.closing.sheet.remove();
    }
    const timer = setTimeout(() => {
      if (this.closing?.sheet === sheet) {
        this.closing = null;
        this.fadeOut(sheet);
      }
    }, WAIT);
    this.closing = { slug, sheet, timer };
  }

  private async runClose(request: BookRequest, sheet: HTMLElement): Promise<void> {
    const layer = this.layer as HTMLElement;
    try {
      const start = this.shelfBox(request.book);
      const end = this.centerBox();
      request.book.style.visibility = 'hidden';
      const book = this.bookClone(layer, request, end);
      const cover = book.querySelector('.bo-cover') as HTMLElement;
      cover.style.transform = 'rotateY(-160deg)';
      await Promise.all([
        sheet.animate([this.rect(this.screenBox()), this.rect(end)], {
          duration: MOVE,
          easing: 'ease-out',
          fill: 'forwards',
        }).finished,
        cover.animate([{ transform: 'rotateY(-160deg)' }, { transform: 'rotateY(0deg)' }], {
          duration: MOVE,
          easing: 'ease-out',
          fill: 'forwards',
        }).finished,
      ]);
      sheet.remove();
      await book.animate([{ transform: 'none' }, { transform: this.fromShelf(start, end) }], {
        duration: MOVE,
        easing: 'cubic-bezier(0.4, 0, 0.2, 1)',
        fill: 'forwards',
      }).finished;
    } catch {
      // Only visual: on any failure the shelf simply shows again.
    } finally {
      layer.replaceChildren();
      request.book.style.visibility = '';
    }
  }

  private fadeOut(sheet: HTMLElement): void {
    sheet
      .animate([{ opacity: 1 }, { opacity: 0 }], { duration: FADE, fill: 'forwards' })
      .finished.catch(() => undefined)
      .finally(() => sheet.remove());
  }

  /** The reader's bars and buttons show only at the end, after the book. */
  private revealChrome(): void {
    const root = document.documentElement;
    if (!root.hasAttribute('data-book-opening')) {
      return;
    }
    root.removeAttribute('data-book-opening');
    if (typeof Element.prototype.animate !== 'function') {
      return;
    }
    for (const el of document.querySelectorAll<HTMLElement>(CHROME)) {
      const to = getComputedStyle(el).opacity || '1';
      el.animate([{ opacity: 0 }, { opacity: to }], { duration: REVEAL, easing: 'ease-out' });
    }
  }

  private waitFor(selector: string, ms: number): Promise<void> {
    const until = performance.now() + ms;
    return new Promise((resolve) => {
      const look = () => {
        if (document.querySelector(selector) || performance.now() > until) {
          resolve();
        } else {
          requestAnimationFrame(look);
        }
      };
      look();
    });
  }

  /**
   * The cover's place on the shelf as seen on screen (the bookcase is itself in 3D): its height,
   * a 2:3 width around the same centre, the same bottom. The clone adds the turn back.
   */
  private shelfBox(book: HTMLElement): Box {
    const r = (book.querySelector('.face') ?? book).getBoundingClientRect();
    // The turn brings the near edge closer, which looks taller: take that back out of the height.
    const rem = parseFloat(getComputedStyle(document.documentElement).fontSize) || 16;
    const lift = (r.height * Math.sin((TURN * Math.PI) / 180)) / (3 * SHELF_PERSPECTIVE_REM * rem);
    const h = r.height / (1 + lift);
    const w = (h * 2) / 3;
    return { x: r.left + r.width / 2 - w / 2, y: r.bottom - h, w, h };
  }

  /** The open book in the middle: about 80 % of the window height, 2:3 like a cover. */
  private centerBox(): Box {
    const h = Math.min(innerHeight * 0.8, innerWidth * 0.8 * 1.5);
    const w = (h * 2) / 3;
    return { x: (innerWidth - w) / 2, y: (innerHeight - h) / 2, w, h };
  }

  private screenBox(): Box {
    return { x: 0, y: 0, w: innerWidth, h: innerHeight };
  }

  /**
   * Transform that puts the clone (placed at `end`) over the book on the shelf: the same bottom
   * centre, the same size, the same turn. The perspective is scaled so it looks like the shelf's.
   */
  private fromShelf(start: Box, end: Box): string {
    const k = start.w / end.w;
    const dx = start.x + start.w / 2 - (end.x + end.w / 2);
    const dy = start.y + start.h - (end.y + end.h);
    const rem = parseFloat(getComputedStyle(document.documentElement).fontSize) || 16;
    const p = (SHELF_PERSPECTIVE_REM * rem) / k;
    return `translate(${dx}px, ${dy}px) scale(${k}) perspective(${p}px) rotateY(${TURN}deg)`;
  }

  private rect(b: Box): Keyframe {
    return { left: `${b.x}px`, top: `${b.y}px`, width: `${b.w}px`, height: `${b.h}px` };
  }

  private part(layer: HTMLElement, cls: string, box: Box): HTMLElement {
    const el = document.createElement('div');
    el.className = cls;
    Object.assign(el.style, this.rect(box));
    layer.append(el);
    return el;
  }

  private bookClone(layer: HTMLElement, request: BookRequest, box: Box): HTMLElement {
    const book = this.part(layer, 'bo-book', box);
    const cover = document.createElement('div');
    cover.className = 'bo-cover';
    const front = document.createElement('div');
    front.className = 'bo-front';
    if (request.cover) {
      const img = document.createElement('img');
      img.alt = '';
      img.src = request.cover;
      front.append(img);
    } else {
      const title = document.createElement('strong');
      title.textContent = request.title;
      const author = document.createElement('span');
      author.textContent = request.author;
      front.append(title, author);
    }
    const back = document.createElement('div');
    back.className = 'bo-back';
    cover.append(front, back);
    book.append(cover);
    return book;
  }
}

/** The layer itself: outside the router outlet, so it stays on screen while the page changes. */
@Component({
  selector: 'app-book-opening',
  template: '',
  host: { 'aria-hidden': 'true' },
  // The parts are made in code, so the styles cannot be scoped by Angular: every class has `bo-`.
  encapsulation: ViewEncapsulation.None,
  styles: `
    app-book-opening {
      position: fixed;
      inset: 0;
      z-index: 50;
      pointer-events: none;
    }
    .bo-sheet,
    .bo-book {
      position: fixed;
    }
    .bo-sheet {
      background: var(--bg);
      border-radius: 4px;
      box-shadow: 0 1rem 3rem rgb(0 0 0 / 0.25);
    }
    .bo-book {
      transform-origin: 50% 100%;
      perspective: 2400px;
    }
    .bo-cover {
      position: absolute;
      inset: 0;
      transform-origin: left center;
      transform-style: preserve-3d;
    }
    .bo-front,
    .bo-back {
      position: absolute;
      inset: 0;
      overflow: hidden;
      backface-visibility: hidden;
      border-radius: 1px 4px 4px 1px;
    }
    .bo-front {
      display: flex;
      flex-direction: column;
      justify-content: center;
      gap: 0.5rem;
      box-sizing: border-box;
      padding: 1.5rem;
      color: var(--fg);
      background: var(--accent-soft);
      box-shadow: 10px 6px 18px rgb(0 0 0 / 0.3);
    }
    .bo-front img {
      position: absolute;
      inset: 0;
      width: 100%;
      height: 100%;
      object-fit: cover;
    }
    .bo-back {
      transform: rotateY(180deg);
      background: var(--panel);
    }
    /* The reader's bars and buttons wait for the end of the animation. */
    html[data-book-opening] app-reader :is(.bar, .fab, .dock, .turn) {
      opacity: 0 !important;
    }
  `,
})
export class BookOpeningLayer {
  constructor() {
    inject(BookOpening).attach(inject(ElementRef<HTMLElement>).nativeElement);
  }
}
