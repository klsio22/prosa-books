import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { AudioService } from './audio.service';

describe('AudioService', () => {
  it('lists the audio of a book and builds sample URLs', () => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    const service = TestBed.inject(AudioService);
    const http = TestBed.inject(HttpTestingController);
    let names: string[] = [];
    service.list('o-idiota').subscribe((files) => (names = files.map((f) => f.name)));
    http.expectOne('/api/books/o-idiota/audio').flush([
      { name: 'capitulo01.mp3', kind: 'chapter', size: 1, url: '/api/books/o-idiota/audio/capitulo01.mp3' },
    ]);
    expect(names).toEqual(['capitulo01.mp3']);
    expect(service.sampleUrl('pm_santa')).toBe('/api/voices/pm_santa/sample');
    http.verify();
  });
});
