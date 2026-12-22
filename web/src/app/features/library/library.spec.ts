import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { Library } from './library';

const BOOK = {
  slug: 'livro-teste',
  title: 'Livro de teste',
  author: 'Autora',
  kind: 'pdf-text',
  pages: 30,
  chapters: 3,
  chaptersWithText: 1,
  chaptersWithAudio: 1,
  chaptersReviewed: 0,
  voice: 'pm_santa',
  speed: 1,
  words: 7,
  audioSeconds: 1362,
};

describe('Library', () => {
  async function render(respond: (h: HttpTestingController) => void) {
    await TestBed.configureTestingModule({
      imports: [Library],
      providers: [provideRouter([]), provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();
    const fixture = TestBed.createComponent(Library);
    const http = TestBed.inject(HttpTestingController);
    fixture.detectChanges();
    respond(http);
    await fixture.whenStable();
    fixture.detectChanges();
    http.verify();
    return fixture.nativeElement as HTMLElement;
  }

  it('shows the books the API returns', async () => {
    const page = await render((h) => h.expectOne('/api/books').flush([BOOK]));
    expect(page.querySelector('h3')?.textContent).toContain('Livro de teste');
    expect(page.textContent).toContain('1 / 3');
    expect(page.textContent).toContain('22 min 42 s');
    expect(page.querySelector('a.btn')?.getAttribute('href')).toBe('/livro/livro-teste');
  });

  it('says when the folder has no books', async () => {
    const page = await render((h) => h.expectOne('/api/books').flush([]));
    expect(page.textContent).toContain('Nenhum livro encontrado');
  });

  it('shows an error when the API fails', async () => {
    const page = await render((h) =>
      h.expectOne('/api/books').flush('x', { status: 500, statusText: 'x' }),
    );
    expect(page.querySelector('[role=alert]')).not.toBeNull();
  });
});
