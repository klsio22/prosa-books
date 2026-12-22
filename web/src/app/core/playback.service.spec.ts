import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { PlaybackService, SavedPosition } from './playback.service';

describe('PlaybackService', () => {
  let service: PlaybackService;
  let http: HttpTestingController;

  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    service = TestBed.inject(PlaybackService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('merges the API and the local copy, the newer one wins', () => {
    const old = '2026-12-22T10:00:00Z';
    const newer = '2026-12-22T11:00:00Z';
    localStorage.setItem(
      'audiobooks.position.livro/capitulo01.mp3',
      JSON.stringify({ file: 'capitulo01.mp3', positionSeconds: 900, durationSeconds: 1362, updatedAt: newer }),
    );
    localStorage.setItem(
      'audiobooks.position.livro/capitulo02.mp3',
      JSON.stringify({ file: 'capitulo02.mp3', positionSeconds: 5, durationSeconds: 900, updatedAt: old }),
    );
    let result: SavedPosition[] = [];
    service.load('livro').subscribe((r) => (result = r));
    http.expectOne('/api/books/livro/positions').flush([
      { file: 'capitulo01.mp3', positionSeconds: 100, durationSeconds: 1362, updatedAt: old },
      { file: 'capitulo02.mp3', positionSeconds: 50, durationSeconds: 900, updatedAt: newer },
    ]);
    expect(result.map((p) => [p.file, p.positionSeconds])).toEqual([
      ['capitulo01.mp3', 900],
      ['capitulo02.mp3', 50],
    ]);
  });

  it('still works with the local copy when the API is down', () => {
    service.saveLocal('livro', 'capitulo01.mp3', 123.456, 1362);
    let result: SavedPosition[] = [];
    service.load('livro').subscribe((r) => (result = r));
    http.expectOne('/api/books/livro/positions').flush('x', { status: 503, statusText: 'x' });
    expect(result[0].positionSeconds).toBe(123.5);
  });

  it('saves to the API and clears both copies', () => {
    service.saveLocal('livro', 'capitulo01.mp3', 10, null);
    service.saveRemote('livro', 'capitulo01.mp3', 10, 1362);
    const put = http.expectOne('/api/books/livro/positions/capitulo01.mp3');
    expect(put.request.method).toBe('PUT');
    expect(put.request.body).toEqual({ positionSeconds: 10, durationSeconds: 1362 });
    put.flush({});
    service.clear('livro', 'capitulo01.mp3');
    expect(http.expectOne('/api/books/livro/positions/capitulo01.mp3').request.method).toBe('DELETE');
    expect(service.local('livro', 'capitulo01.mp3')).toBeNull();
  });
});
