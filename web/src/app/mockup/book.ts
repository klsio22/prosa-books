import { Component, DestroyRef, computed, inject, signal } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { catchError, map, of } from 'rxjs';
import { AudioService } from '../core/audio.service';
import { ToastService } from '../core/toast.service';
import { RouterLink } from '@angular/router';
import { STRINGS } from '../strings';
import {
  BOOKS,
  CHAPTERS,
  FULL_BOOK_FILE,
  KOKORO_SPEED,
  PLACEHOLDER_TEXT,
  REMOVED_LINES,
  TEXT_STATUS_LABEL,
  TRACKS,
  TRACK_STATE_LABEL,
  VOICES,
  formatDuration,
  minutesFor,
} from './mockup-data';
import { JobBar } from './job-bar';

@Component({
  selector: 'app-mockup-book',
  imports: [RouterLink, JobBar],
  templateUrl: './book.html',
  styleUrl: './book.css',
})
export class MockupBook {
  protected readonly text = STRINGS.mockup;
  protected readonly book = BOOKS[0];
  protected readonly voices = VOICES;
  protected readonly tracks = TRACKS;
  protected readonly removedLines = REMOVED_LINES;
  protected readonly placeholderText = PLACEHOLDER_TEXT;
  protected readonly textStatus = TEXT_STATUS_LABEL;
  protected readonly trackState = TRACK_STATE_LABEL;
  protected readonly minutesFor = minutesFor;

  protected readonly chapters = signal(CHAPTERS.map((c) => ({ ...c })));
  protected readonly voice = signal('pm_santa');
  protected readonly speed = signal(1);
  protected readonly page = signal(37);

  private readonly audio = inject(AudioService);
  private readonly toasts = inject(ToastService);

  /** URLs of the MP3 files that really exist, by file name (empty when the API is down). */
  private readonly available = toSignal(
    this.audio.list(this.book.slug).pipe(
      map((files) => new Map(files.map((f) => [f.name, f.url]))),
      catchError(() => of(new Map<string, string>())),
    ),
    { initialValue: new Map<string, string>() },
  );
  protected readonly fullBookUrl = computed(() => this.available().get(FULL_BOOK_FILE) ?? null);
  protected readonly playing = signal<{ label: string; src: string } | null>(null);
  protected readonly sampleVoice = signal<string | null>(null);
  private sample?: HTMLAudioElement;

  constructor() {
    inject(DestroyRef).onDestroy(() => this.sample?.pause());
  }

  protected trackUrl(file?: string): string | null {
    return file ? (this.available().get(file) ?? null) : null;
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
    const audio = new Audio(this.audio.sampleUrl(voice));
    audio.onended = () => this.sampleVoice.set(null);
    this.sample = audio;
    // play() returns a Promise in browsers; guard for environments that return nothing.
    Promise.resolve(audio.play()).catch(() => {
      this.sampleVoice.set(null);
      this.toasts.show('error', STRINGS.mockup.audioError);
    });
  }

  protected audioFailed(): void {
    this.toasts.show('error', STRINGS.mockup.audioError);
  }

  protected readonly knownWords = computed(() =>
    this.chapters().reduce((sum, c) => sum + (c.words ?? 0), 0),
  );
  protected readonly audioEstimate = computed(() => formatDuration(minutesFor(this.knownWords())));
  protected readonly generationEstimate = computed(() =>
    formatDuration(Math.round(minutesFor(this.knownWords()) / KOKORO_SPEED)),
  );

  protected toggle(number: number): void {
    this.chapters.update((list) => list.map((c) => (c.number === number ? { ...c, selected: !c.selected } : c)));
  }

  protected movePage(step: number): void {
    this.page.update((p) => Math.min(52, Math.max(37, p + step)));
  }

  protected setSpeed(event: Event): void {
    this.speed.set(Number((event.target as HTMLInputElement).value));
  }
}
