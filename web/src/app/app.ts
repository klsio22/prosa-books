import { Component, computed, inject } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { RouterOutlet } from '@angular/router';
import { catchError, map, of, startWith } from 'rxjs';
import { HealthService } from './core/health.service';
import { STRINGS } from './strings';

type HealthState = 'checking' | 'ok' | 'degraded' | 'error';

@Component({
  imports: [RouterOutlet],
  selector: 'app-root',
  styleUrl: './app.css',
  templateUrl: './app.html',
})
export class App {
  protected readonly text = STRINGS;

  private readonly state = toSignal(
    inject(HealthService)
      .check()
      .pipe(
        map((h): HealthState => (h.status === 'ok' ? 'ok' : 'degraded')),
        catchError(() => of<HealthState>('error')),
        startWith<HealthState>('checking'),
      ),
    { requireSync: true },
  );

  protected readonly healthState = this.state;

  protected readonly healthMessage = computed(() => {
    switch (this.state()) {
      case 'checking':
        return STRINGS.healthChecking;
      case 'ok':
        return STRINGS.healthOk;
      case 'degraded':
        return STRINGS.healthDegraded;
      default:
        return STRINGS.healthError;
    }
  });
}
