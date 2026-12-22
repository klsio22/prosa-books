import { Component, DestroyRef, computed, inject } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { NavigationEnd, Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { filter, map } from 'rxjs';
import { HealthMonitor } from './core/health-monitor.service';
import { ThemeToggle } from './shared/theme-toggle';
import { ToastStack } from './shared/toast-stack';
import { STRINGS } from './strings';

@Component({
  imports: [RouterOutlet, RouterLink, RouterLinkActive, ThemeToggle, ToastStack],
  selector: 'app-root',
  styleUrl: './app.css',
  host: { '[class.reader]': 'reader()' },
  templateUrl: './app.html',
})
export class App {
  protected readonly text = STRINGS;
  private readonly health = inject(HealthMonitor);
  protected readonly healthState = this.health.state;
  private readonly router = inject(Router);
  /** The reader (spec 027) uses the whole screen and its own top bar. */
  protected readonly reader = toSignal(
    this.router.events.pipe(
      filter((e) => e instanceof NavigationEnd),
      map(() => this.router.url.startsWith('/ler/')),
    ),
    { initialValue: this.router.url.startsWith('/ler/') },
  );

  protected readonly healthMessage = computed(() => {
    switch (this.healthState()) {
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

  constructor() {
    this.health.start(inject(DestroyRef));
  }
}
