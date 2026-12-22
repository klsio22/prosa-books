import { HttpClient, provideHttpClient, withInterceptors } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { writeHeaderInterceptor } from './write-header.interceptor';

describe('writeHeaderInterceptor', () => {
  it('adds the header to changing requests only', () => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(withInterceptors([writeHeaderInterceptor])), provideHttpClientTesting()],
    });
    const http = TestBed.inject(HttpClient);
    const ctrl = TestBed.inject(HttpTestingController);
    http.get('/api/books').subscribe();
    http.put('/api/x', {}).subscribe();
    expect(ctrl.expectOne('/api/books').request.headers.has('X-Audiobooks')).toBe(false);
    expect(ctrl.expectOne('/api/x').request.headers.get('X-Audiobooks')).toBe('1');
    ctrl.verify();
  });
});
