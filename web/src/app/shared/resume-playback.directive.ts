import { DOCUMENT } from '@angular/common';
import { DestroyRef, Directive, ElementRef, inject, input } from '@angular/core';
import { END_MARGIN, PlaybackService } from '../core/playback.service';

const LOCAL_EVERY_MS = 2000;
const REMOTE_EVERY_MS = 10000;

/**
 * Put on an <audio>: seeks to the saved position when the file loads, and saves the position
 * while playing (local copy every 2 s, API every 10 s), on pause, on seek and when the page hides.
 * Reaching the end clears it.
 */
@Directive({
  selector: 'audio[appResume]',
  host: {
    '(loadedmetadata)': 'restore()',
    '(timeupdate)': 'tick()',
    '(pause)': 'saveNow()',
    '(seeked)': 'saveNow()',
    '(ended)': 'finished()',
  },
})
export class ResumePlayback {
  readonly book = input.required<string>();
  readonly file = input.required<string>();
  /** Seconds to start from (already merged local and remote copies). */
  readonly startAt = input<number>(0);

  private readonly audio = inject<ElementRef<HTMLAudioElement>>(ElementRef).nativeElement;
  private readonly playback = inject(PlaybackService);
  private lastLocal = 0;
  private lastRemote = 0;

  constructor() {
    const doc = inject(DOCUMENT);
    const onHide = () => {
      if (doc.visibilityState === 'hidden' && this.audio.currentTime > 0) {
        this.save(true);
      }
    };
    doc.addEventListener('visibilitychange', onHide);
    inject(DestroyRef).onDestroy(() => {
      doc.removeEventListener('visibilitychange', onHide);
      if (this.audio.currentTime > 0 && !this.audio.ended) {
        this.save(false);
      }
    });
  }

  protected restore(): void {
    const at = this.startAt();
    const duration = this.audio.duration;
    if (at > 0 && (!Number.isFinite(duration) || at < duration - END_MARGIN)) {
      this.audio.currentTime = at;
    }
  }

  protected tick(): void {
    const now = Date.now();
    if (now - this.lastLocal >= LOCAL_EVERY_MS) {
      this.lastLocal = now;
      this.playback.saveLocal(this.book(), this.file(), this.audio.currentTime, this.duration());
    }
    if (now - this.lastRemote >= REMOTE_EVERY_MS) {
      this.lastRemote = now;
      this.playback.saveRemote(this.book(), this.file(), this.audio.currentTime, this.duration());
    }
  }

  protected saveNow(): void {
    if (!this.audio.ended) {
      this.save(false);
    }
  }

  protected finished(): void {
    this.playback.clear(this.book(), this.file());
  }

  private save(keepalive: boolean): void {
    this.playback.saveLocal(this.book(), this.file(), this.audio.currentTime, this.duration());
    this.playback.saveRemote(this.book(), this.file(), this.audio.currentTime, this.duration(), keepalive);
    this.lastRemote = Date.now();
  }

  private duration(): number | null {
    return Number.isFinite(this.audio.duration) ? this.audio.duration : null;
  }
}
