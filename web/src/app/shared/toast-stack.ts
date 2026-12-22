import { Component, inject } from '@angular/core';
import { ToastService } from '../core/toast.service';
import { STRINGS } from '../strings';

@Component({
  selector: 'app-toast-stack',
  host: { '(document:keydown.escape)': 'closeLast()' },
  template: `
    <div class="stack">
      @for (toast of toasts.toasts(); track toast.id) {
        <div
          class="toast"
          [class]="'toast t-' + toast.kind"
          [attr.role]="toast.kind === 'error' || toast.kind === 'warning' ? 'alert' : 'status'"
        >
          <span class="msg">{{ toast.message }}</span>
          @if (toast.action; as action) {
            <button type="button" class="btn small" (click)="action.run()">{{ action.label }}</button>
          }
          <button type="button" class="close" [attr.aria-label]="text.close" (click)="toasts.dismiss(toast.id)">
            ×
          </button>
        </div>
      }
    </div>
  `,
  styles: `
    .stack {
      position: fixed;
      right: 1rem;
      bottom: 1rem;
      z-index: 10;
      display: grid;
      gap: 0.5rem;
      width: min(26rem, calc(100vw - 2rem));
    }
    .toast {
      display: flex;
      align-items: center;
      gap: 0.75rem;
      padding: 0.6rem 0.6rem 0.6rem 0.9rem;
      background: var(--panel);
      color: var(--fg);
      border: 2px solid var(--fg);
      border-left-width: 8px;
      border-radius: 0.5rem;
      box-shadow: 4px 4px 0 var(--fg);
      animation: enter 160ms ease-out;
    }
    .t-success { border-left-color: var(--ok); }
    .t-warning, .t-error { border-left-color: var(--warn); }
    .msg { flex: 1; }
    .close {
      border: 0;
      background: transparent;
      color: var(--fg);
      font-size: 1.4rem;
      line-height: 1;
      padding: 0 0.35rem;
      cursor: pointer;
    }
    @keyframes enter {
      from { transform: translateY(0.5rem); opacity: 0; }
    }
    @media (prefers-reduced-motion: reduce) {
      .toast { animation: none; }
    }
  `,
})
export class ToastStack {
  protected readonly toasts = inject(ToastService);
  protected readonly text = STRINGS;

  protected closeLast(): void {
    const list = this.toasts.toasts();
    if (list.length) {
      this.toasts.dismiss(list[list.length - 1].id);
    }
  }
}
