import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { ReadingPlace, ReadingPlaceService } from './reading-place.service';

describe('ReadingPlaceService', () => {
  let service: ReadingPlaceService;
  let http: HttpTestingController;

  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    service = TestBed.inject(ReadingPlaceService);
    http = TestBed.inject(HttpTestingController);
  });

  it('saves locally and to the API', () => {
    service.save('livro-teste', 2);
    const req = http.expectOne('/api/books/livro-teste/reading');
    expect(req.request.method).toBe('PUT');
    expect(req.request.body).toEqual({ chapter: 2, paragraph: 0 });
    expect(JSON.parse(localStorage.getItem('audiobooks.reading.livro-teste') ?? '{}').chapter).toBe(2);
  });

  it('takes the newer of the database and the local copy', () => {
    localStorage.setItem('audiobooks.reading.livro-teste', JSON.stringify({ chapter: 3, updatedAt: '2026-12-22T10:00:00Z' }));
    let got: ReadingPlace | null = null;
    service.load('livro-teste').subscribe((n) => (got = n));
    http.expectOne('/api/books/livro-teste/reading').flush({ chapter: 2, paragraph: 9, updatedAt: '2026-12-22T09:00:00Z' });
    // The local copy is newer; it was saved before paragraphs existed, so it starts at 0.
    expect(got).toEqual({ chapter: 3, paragraph: 0 });
    service.load('livro-teste').subscribe((n) => (got = n));
    http.expectOne('/api/books/livro-teste/reading').flush({ chapter: 5, paragraph: 12, updatedAt: '2026-12-22T11:00:00Z' });
    expect(got).toEqual({ chapter: 5, paragraph: 12 });
  });

  it('works without the database and without anything saved', () => {
    let got: ReadingPlace | null | undefined;
    service.load('livro-teste').subscribe((n) => (got = n));
    http.expectOne('/api/books/livro-teste/reading').flush('down', { status: 503, statusText: 'x' });
    expect(got).toBeNull();
  });

  it('spaces the API saves while pages turn, and always sends the last place', () => {
    vi.useFakeTimers();
    service.save('livro-teste', 1, 3);
    expect(http.expectOne('/api/books/livro-teste/reading').request.body).toEqual({ chapter: 1, paragraph: 3 });
    service.save('livro-teste', 1, 7);
    service.save('livro-teste', 1, 12);
    http.expectNone('/api/books/livro-teste/reading');
    expect(JSON.parse(localStorage.getItem('audiobooks.reading.livro-teste') ?? '{}').paragraph).toBe(12);
    vi.advanceTimersByTime(2000);
    expect(http.expectOne('/api/books/livro-teste/reading').request.body).toEqual({ chapter: 1, paragraph: 12 });
  });

  afterEach(() => vi.useRealTimers());
});
