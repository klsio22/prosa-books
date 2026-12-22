import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { BooksService } from './books.service';

describe('BooksService', () => {
  let service: BooksService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(BooksService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('calls the read only API routes', () => {
    service.list().subscribe();
    service.get('o-idiota').subscribe();
    service.chapters('o-idiota').subscribe();
    service.text('o-idiota', 2).subscribe();
    service.audio('o-idiota').subscribe();
    for (const url of [
      '/api/books',
      '/api/books/o-idiota',
      '/api/books/o-idiota/chapters',
      '/api/books/o-idiota/chapters/2/text',
      '/api/books/o-idiota/audio',
    ]) {
      http.expectOne(url).flush([]);
    }
  });

  it('builds page and sample URLs and escapes the slug', () => {
    expect(service.pageUrl('o-idiota', 37)).toBe('/api/books/o-idiota/pages/37.png');
    expect(service.sampleUrl('pm_santa')).toBe('/api/voices/pm_santa/sample');
    expect(service.pageUrl('a/b', 1)).toBe('/api/books/a%2Fb/pages/1.png');
  });
});
