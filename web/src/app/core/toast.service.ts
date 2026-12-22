import { Injectable, signal } from '@angular/core';

/** Toasts are only for results and problems: success, warning or error. Plain information goes in the page. */
export type ToastKind = 'success' | 'warning' | 'error';

export interface ToastAction {
  label: string;
  run: () => void;
}

export interface ToastOptions {
  /** Milliseconds before it hides by itself; 0 keeps it until closed. */
  timeout?: number;
  action?: ToastAction;
  /** Same key replaces the toast already shown with it (no piles of the same message). */
  key?: string;
  onDismiss?: () => void;
}

export interface Toast {
  id: number;
  kind: ToastKind;
  message: string;
  action?: ToastAction;
  key?: string;
  onDismiss?: () => void;
}

const DEFAULT_TIMEOUT = 4000;

/** Short messages in a corner of the screen. Errors stay until closed or replaced. */
@Injectable({ providedIn: 'root' })
export class ToastService {
  private nextId = 1;
  private readonly timers = new Map<number, ReturnType<typeof setTimeout>>();
  private readonly list = signal<Toast[]>([]);
  readonly toasts = this.list.asReadonly();

  show(kind: ToastKind, message: string, options: ToastOptions = {}): number {
    if (options.key) {
      this.dismissKey(options.key, false);
    }
    const id = this.nextId++;
    const { action, key, onDismiss } = options;
    this.list.update((list) => [...list, { id, kind, message, action, key, onDismiss }]);
    const timeout = options.timeout ?? (kind === 'error' ? 0 : DEFAULT_TIMEOUT);
    if (timeout > 0) {
      this.timers.set(
        id,
        setTimeout(() => this.remove(id, false), timeout),
      );
    }
    return id;
  }

  /** Closed by the user: runs onDismiss. */
  dismiss(id: number): void {
    this.remove(id, true);
  }

  dismissKey(key: string, byUser = false): void {
    for (const toast of this.list().filter((t) => t.key === key)) {
      this.remove(toast.id, byUser);
    }
  }

  has(key: string): boolean {
    return this.list().some((t) => t.key === key);
  }

  private remove(id: number, byUser: boolean): void {
    const toast = this.list().find((t) => t.id === id);
    if (!toast) {
      return;
    }
    clearTimeout(this.timers.get(id));
    this.timers.delete(id);
    this.list.update((list) => list.filter((t) => t.id !== id));
    if (byUser) {
      toast.onDismiss?.();
    }
  }
}
