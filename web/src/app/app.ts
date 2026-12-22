import { Component, DestroyRef, computed, inject } from '@angular/core';
import { RouterLink, RouterOutlet } from '@angular/router';
import { HealthMonitor } from './core/health-monitor.service';
import { ThemeToggle } from './shared/theme-toggle';
import { ToastStack } from './shared/toast-stack';
import { STRINGS } from './strings';

@Component({
  imports: [RouterOutlet, RouterLink, ThemeToggle, ToastStack],
  selector: 'app-root',
  styleUrl: './app.css',
  templateUrl: './app.html',
})
export class App {
  protected readonly text = STRINGS;
  private readonly health = inject(HealthMonitor);
  protected readonly healthState = this.health.state;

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
