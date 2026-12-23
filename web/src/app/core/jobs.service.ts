import { HttpClient } from '@angular/common/http';
import { DestroyRef, Injectable, NgZone, inject, signal } from '@angular/core';
import { Observable } from 'rxjs';

export type JobStatus = 'queued' | 'running' | 'done' | 'failed' | 'cancelled';

export interface Job {
  id: number;
  kind: string;
  book: string;
  chapters: number[];
  voice: string;
  status: JobStatus;
  progress: number;
  message: string;
  error: string;
  cancelRequested: boolean;
  createdAt: string;
  finishedAt: string | null;
}

/** Jobs from the API, kept live with Server-Sent Events (EventSource reconnects by itself). */
@Injectable({ providedIn: 'root' })
export class JobsService {
  private readonly http = inject(HttpClient);
  private readonly zone = inject(NgZone);
  private source?: EventSource;
  readonly jobs = signal<Job[]>([]);
  readonly connected = signal(false);

  constructor() {
    inject(DestroyRef).onDestroy(() => this.source?.close());
  }

  /** Opens the event stream once (no-op when EventSource is missing, as in unit tests). */
  connect(): void {
    if (this.source || typeof EventSource === 'undefined') {
      return;
    }
    const source = new EventSource('/api/events');
    source.addEventListener('jobs', (event) => {
      const jobs = JSON.parse((event as MessageEvent<string>).data) as Job[];
      this.zone.run(() => this.jobs.set(jobs));
    });
    source.onopen = () => this.zone.run(() => this.connected.set(true));
    source.onerror = () => this.zone.run(() => this.connected.set(false));
    this.source = source;
  }

  narrate(book: string, chapters: number[], voice: string, speed: number): Observable<Job> {
    return this.http.post<Job>('/api/jobs', { kind: 'narrate', book, chapters, voice, speed });
  }

  /**
   * Whisper timing of finished chapters for read along (spec 020). The job kind keeps its old
   * name "check"; the API picks the model (small, or medium when only medium is downloaded).
   */
  timing(book: string, chapters: number[]): Observable<Job> {
    return this.http.post<Job>('/api/jobs', { kind: 'check', book, chapters });
  }

  cancel(id: number): Observable<Job> {
    return this.http.post<Job>(`/api/jobs/${id}/cancel`, {});
  }

  /** Puts a job the API just returned in the list right away (the stream confirms it later). */
  upsert(job: Job): void {
    this.jobs.update((list) => [job, ...list.filter((j) => j.id !== job.id)]);
  }
}
