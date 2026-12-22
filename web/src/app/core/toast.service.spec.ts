import { TestBed } from '@angular/core/testing';
import { ToastService } from './toast.service';

describe('ToastService', () => {
  let toasts: ToastService;

  beforeEach(() => {
    vi.useFakeTimers();
    toasts = TestBed.inject(ToastService);
  });

  afterEach(() => vi.useRealTimers());

  it('hides a success message by itself', () => {
    toasts.show('success', 'ok');
    expect(toasts.toasts().length).toBe(1);
    vi.advanceTimersByTime(4000);
    expect(toasts.toasts().length).toBe(0);
  });

  it('keeps an error until it is closed', () => {
    const id = toasts.show('error', 'down');
    vi.advanceTimersByTime(60000);
    expect(toasts.toasts().length).toBe(1);
    toasts.dismiss(id);
    expect(toasts.toasts().length).toBe(0);
  });

  it('replaces a toast with the same key', () => {
    toasts.show('error', 'first', { key: 'health' });
    toasts.show('success', 'second', { key: 'health' });
    expect(toasts.toasts().map((t) => t.message)).toEqual(['second']);
  });

  it('runs onDismiss only when the user closes it', () => {
    const onDismiss = vi.fn();
    toasts.show('success', 'auto', { timeout: 100, onDismiss });
    vi.advanceTimersByTime(100);
    expect(onDismiss).not.toHaveBeenCalled();
    const id = toasts.show('warning', 'manual', { timeout: 0, onDismiss });
    toasts.dismiss(id);
    expect(onDismiss).toHaveBeenCalledOnce();
  });
});
