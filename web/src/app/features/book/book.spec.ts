import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { ActivatedRoute, convertToParamMap, provideRouter } from '@angular/router';
import { of } from 'rxjs';
import { BookPage } from './book';

const BOOK = {
  slug: 'livro-teste',
  title: 'Livro de teste',
  author: 'Autora',
  kind: 'pdf-text',
  pages: 30,
  chapters: 3,
  chaptersWithText: 1,
  chaptersWithAudio: 1,
  words: 7,
  audioSeconds: 1362,
};
const CHAPTERS = [
  {
    number: 1,
    part: 1,
    chapter: 'I',
    firstPage: 3,
    lastPage: 5,
    words: 7,
    hasText: true,
    audioSeconds: 1362,
    audioUrl: '/api/books/livro-teste/audio/capitulo01.mp3',
    downloadName: 'livro_de_teste_capitulo_01.mp3',
  },
  {
    number: 2,
    part: 1,
    chapter: 'II',
    firstPage: 6,
    lastPage: 9,
    words: null,
    hasText: false,
    audioSeconds: null,
    audioUrl: null,
    downloadName: null,
  },
  {
    number: 3,
    part: 2,
    chapter: 'I',
    firstPage: 10,
    lastPage: 12,
    words: null,
    hasText: false,
    audioSeconds: null,
    audioUrl: null,
    downloadName: null,
  },
];

describe('BookPage', () => {
  async function render(slug = 'livro-teste', fail = false) {
    await TestBed.configureTestingModule({
      imports: [BookPage],
      providers: [
        provideRouter([]),
        provideHttpClient(),
        provideHttpClientTesting(),
        { provide: ActivatedRoute, useValue: { paramMap: of(convertToParamMap({ slug })) } },
      ],
    }).compileComponents();
    const fixture = TestBed.createComponent(BookPage);
    const http = TestBed.inject(HttpTestingController);
    fixture.detectChanges();
    if (fail) {
      http.expectOne(`/api/books/${slug}`).flush('x', { status: 404, statusText: 'Not Found' });
      // forkJoin cancels the other requests after the 404.
      http.match(() => true).filter((r) => !r.cancelled).forEach((r) => r.flush([]));
    } else {
      http.expectOne('/api/books/livro-teste').flush(BOOK);
      http.expectOne('/api/books/livro-teste/chapters').flush(CHAPTERS);
      http
        .expectOne('/api/books/livro-teste/audio')
        .flush([
          {
            name: 'livro-teste-completo.mp3',
            kind: 'book',
            size: 1,
            url: '/api/books/livro-teste/audio/livro-teste-completo.mp3',
            downloadName: 'livro_de_teste_completo.mp3',
          },
        ]);
      fixture.detectChanges();
      await fixture.whenStable();
      http
        .expectOne('/api/books/livro-teste/chapters/1/text')
        .flush({ number: 1, text: 'Texto real do capítulo.' });
    }
    await fixture.whenStable();
    fixture.detectChanges();
    return { fixture, http, page: fixture.nativeElement as HTMLElement };
  }

  it('shows the real book data and the chapters grouped by part', async () => {
    const { page } = await render();
    expect(page.querySelector('#p01 h3')?.textContent).toContain('Livro de teste');
    const parts = [...page.querySelectorAll('.part-row th')].map((th) => th.textContent?.trim());
    expect(parts).toEqual(['Parte I', 'Parte II']);
    expect(page.querySelectorAll('#p02 tbody tr:not(.part-row)').length).toBe(3);
  });

  it('shows the chapter text and the PDF page in the review panel', async () => {
    const { page } = await render();
    expect((page.querySelector('#chapter-text') as HTMLTextAreaElement).value).toBe(
      'Texto real do capítulo.',
    );
    expect(page.querySelector('.page-img')?.getAttribute('src')).toBe(
      '/api/books/livro-teste/pages/3.png',
    );
  });

  it('moves between pages only inside the chapter', async () => {
    const { page, fixture } = await render();
    const [prev, next] = [...page.querySelectorAll('figcaption button')] as HTMLButtonElement[];
    expect(prev.disabled).toBe(true);
    next.click();
    next.click();
    fixture.detectChanges();
    expect(page.querySelector('.page-img')?.getAttribute('src')).toBe(
      '/api/books/livro-teste/pages/5.png',
    );
    expect(next.disabled).toBe(true);
  });

  it('lists only chapters with audio and plays them', async () => {
    const { page, fixture } = await render();
    const tracks = page.querySelectorAll('.track');
    expect(tracks.length).toBe(1);
    (tracks[0].querySelector('button') as HTMLButtonElement).click();
    fixture.detectChanges();
    expect(page.querySelector('.player audio')?.getAttribute('src')).toBe(
      '/api/books/livro-teste/audio/capitulo01.mp3',
    );
    expect(page.querySelector('a[href$="livro-teste-completo.mp3"]')?.getAttribute('download')).toBe(
      'livro_de_teste_completo.mp3',
    );
    expect(tracks[0].querySelector('a')?.getAttribute('download')).toBe('livro_de_teste_capitulo_01.mp3');
  });

  it('chooses a voice', async () => {
    const { page, fixture } = await render();
    const dora = page.querySelector('.voice .choose') as HTMLButtonElement;
    dora.click();
    fixture.detectChanges();
    expect(dora.getAttribute('aria-pressed')).toBe('true');
  });

  it('says when the book does not exist', async () => {
    const { page } = await render('nada', true);
    expect(page.querySelector('[role=alert]')?.textContent).toContain('Livro não encontrado');
  });
});
