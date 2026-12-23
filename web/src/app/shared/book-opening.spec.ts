import { Component } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { BookOpening, BookRequest } from './book-opening';

@Component({ selector: 'app-reader', template: '<article class="book"></article>' })
class FakeReader {}

describe('BookOpening', () => {
  let service: BookOpening;
  let router: Router;
  let reduce = false;
  const original = Element.prototype.animate;

  const click = (init: MouseEventInit = {}) => new MouseEvent('click', { button: 0, ...init });
  const request = (): BookRequest => {
    const book = document.createElement('a');
    document.body.append(book);
    return { slug: 'livro-teste', book, cover: null, title: 'Livro', author: 'Autor' };
  };

  beforeEach(() => {
    reduce = false;
    vi.stubGlobal('matchMedia', (q: string) => ({ matches: reduce && q.includes('reduce') }));
    // jsdom has no Web Animations: every animation ends at once.
    Element.prototype.animate = function () {
      return { finished: Promise.resolve(), cancel() {} } as unknown as Animation;
    };
    TestBed.configureTestingModule({
      providers: [provideRouter([{ path: 'ler/:slug', component: FakeReader }])],
    });
    service = TestBed.inject(BookOpening);
    router = TestBed.inject(Router);
    service.attach(document.createElement('div'));
  });

  afterEach(() => {
    Element.prototype.animate = original;
    vi.unstubAllGlobals();
    document.documentElement.removeAttribute('data-book-opening');
  });

  it('leaves the link alone with reduced motion: the browser navigates at once', () => {
    reduce = true;
    const navigate = vi.spyOn(router, 'navigate');
    expect(service.open(click(), request())).toBe(false);
    expect(navigate).not.toHaveBeenCalled();
  });

  it('does not take a Ctrl, Cmd, Shift or middle click', () => {
    for (const init of [{ ctrlKey: true }, { metaKey: true }, { shiftKey: true }, { button: 1 }]) {
      expect(service.open(click(init), request())).toBe(false);
    }
  });

  it('animates once and ignores clicks during the animation, then opens the reader', async () => {
    const navigate = vi.spyOn(router, 'navigate');
    const r = request();
    expect(service.open(click(), r)).toBe(true);
    expect(service.open(click(), r)).toBe(true);
    expect(service.open(click(), r)).toBe(true);
    expect(r.book.style.visibility).toBe('hidden');
    // The reader's bars wait for the end.
    expect(document.documentElement.hasAttribute('data-book-opening')).toBe(true);
    await vi.waitFor(() => expect(navigate).toHaveBeenCalledTimes(1));
    expect(navigate).toHaveBeenCalledWith(['/ler', 'livro-teste']);
    // No router outlet here: the reader never shows, so the page fades after the 1.5 s limit.
    await vi.waitFor(() => expect(document.documentElement.hasAttribute('data-book-opening')).toBe(false), {
      timeout: 3000,
    });
    expect(r.book.style.visibility).toBe('');
  });

  it('waits for the shelf after leaving the reader, only for a valid book', async () => {
    await router.navigateByUrl('/ler/livro-teste');
    void router.navigateByUrl('/');
    expect(service.pendingClose).toBe('livro-teste');
  });
});
