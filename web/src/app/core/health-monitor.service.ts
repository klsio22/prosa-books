import { DestroyRef, Injectable, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { Subject, catchError, interval, map, merge, of, startWith, switchMap } from 'rxjs';
import { STRINGS } from '../strings';
import { HealthService } from './health.service';
import { ToastService } from './toast.service';

export type HealthState = 'checking' | 'ok' | 'degraded' | 'error';

export const HEALTH_POLL_MS = 15000;
const KEY = 'health';

/**
 * Checks /api/health every 15 s. No toast while all is fine (the header dot shows it);
 * an error alert stays while something is wrong, and a success toast says when it is back.
 */
@Injectable({ providedIn: 'root' })
export class HealthMonitor {
  private readonly api = inject(HealthService);
  private readonly toasts = inject(ToastService);
  private readonly retry$ = new Subject<void>();
  readonly state = signal<HealthState>('checking');

  start(destroyRef: DestroyRef): void {
    merge(interval(HEALTH_POLL_MS), this.retry$)
      .pipe(
        startWith(0),
        switchMap(() =>
          this.api.check().pipe(
            map((h): HealthState => (h.status === 'ok' ? 'ok' : 'degraded')),
            catchError(() => of<HealthState>('error')),
          ),
        ),
        takeUntilDestroyed(destroyRef),
      )
      .subscribe((next) => this.update(next));
  }

  retryNow(): void {
    this.retry$.next();
  }

  private update(next: HealthState): void {
    const previous = this.state();
    this.state.set(next);
    if (next === previous) {
      return;
    }
    if (next === 'ok') {
      if (previous === 'checking') {
        return; // All fine on start: the green dot says it, no toast.
      }
      this.toasts.show('success', STRINGS.healthBack, { key: KEY });
      return;
    }
    const message = next === 'degraded' ? STRINGS.healthDegraded : STRINGS.healthError;
    this.toasts.show('error', message, {
      key: KEY,
      action: { label: STRINGS.retryNow, run: () => this.retryNow() },
    });
  }
}
