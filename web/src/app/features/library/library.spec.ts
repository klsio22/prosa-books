import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ApplicationRef } from '@angular/core';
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
  let lastFixture: { componentInstance: Library; detectChanges: () => void };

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
    lastFixture = fixture;
    return fixture.nativeElement as HTMLElement;
  }

  it('shows the books the API returns', async () => {
    const page = await render((h) => h.expectOne('/api/books').flush([BOOK]));
    expect(page.querySelector('h2')?.textContent).toContain('Livro de teste');
    expect(page.textContent).toContain('1 de 3 capítulos com áudio');
    expect(page.textContent).toContain('22 min 42 s');
    // The cover opens the reader; the gear opens the book settings.
    const cover = page.querySelector('a.book');
    expect(cover?.getAttribute('href')).toBe('/ler/livro-teste');
    expect(cover?.querySelector('img')?.getAttribute('src')).toBe(
      '/api/books/livro-teste/cover.png',
    );
    const read = page.querySelector('.actions a[data-variant=primary]');
    expect(read?.getAttribute('href')).toBe('/ler/livro-teste');
    expect(read?.getAttribute('aria-label')).toBe('Ler Livro de teste');
    const gear = page.querySelector('a.gear');
    expect(gear?.getAttribute('href')).toBe('/livro/livro-teste');
    expect(gear?.getAttribute('aria-label')).toBe('Ajustes de Livro de teste');
  });

  it('shows a plain cover with the title when there is no cover image', async () => {
    const page = await render((h) =>
      h.expectOne('/api/books').flush([BOOK, { ...BOOK, slug: 'epub', kind: 'epub' }]),
    );
    const covers = page.querySelectorAll('a.book');
    // An EPUB without a cover answers 404, like a PDF whose page could not be drawn.
    expect(covers[1].querySelector('img')?.getAttribute('src')).toBe('/api/books/epub/cover.png');
    covers[0].querySelector('img')?.dispatchEvent(new Event('error'));
    await new Promise((r) => setTimeout(r));
    (TestBed.inject(ApplicationRef) as ApplicationRef).tick();
    expect(covers[0].querySelector('img')).toBeNull();
    expect(covers[0].textContent).toContain('Livro de teste');
  });

  it('offers to add a book', async () => {
    const page = await render((h) => h.expectOne('/api/books').flush([]));
    expect(page.querySelector('a.add')?.getAttribute('href')).toBe('/adicionar');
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

  it('puts at most four books on a shelf and opens new shelves for more', async () => {
    const books = Array.from({ length: 6 }, (_, i) => ({
      ...BOOK,
      slug: `livro-${i}`,
      title: `Livro ${i}`,
    }));
    const page = await render((h) => h.expectOne('/api/books').flush(books));
    (
      lastFixture.componentInstance as unknown as { columns: { set: (n: number) => void } }
    ).columns.set(4);
    lastFixture.detectChanges();
    const shelves = Array.from(page.querySelectorAll('.niche')).map(
      (n) => n.querySelectorAll('.slot').length,
    );
    // Six books and the "add" slot: four on the first shelf, three on the second.
    expect(shelves).toEqual([4, 3]);
    expect(page.querySelectorAll('[role=listitem]').length).toBe(7);
  });
});
