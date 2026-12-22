import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { ActivatedRoute, convertToParamMap, provideRouter } from '@angular/router';
import { of } from 'rxjs';
import { ToastService } from '../../core/toast.service';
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
  chaptersReviewed: 0,
  voice: 'pm_santa',
  speed: 1,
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
    audioUrl: '/api/books/livro-teste/audio/chapter01.mp3',
    downloadName: 'livro_de_teste_capitulo_01.mp3',
    review: 'none',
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
    review: 'none',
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
    review: 'none',
  },
];

describe('BookPage', () => {
  async function render(slug = 'livro-teste', fail = false, book: object = BOOK) {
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
      http.expectOne('/api/books/livro-teste').flush(book);
      http.expectOne('/api/books/livro-teste/chapters').flush(CHAPTERS);
      http
        .expectOne('/api/books/livro-teste/audio')
        .flush([
          {
            name: 'livro-teste-full.mp3',
            kind: 'book',
            size: 1,
            url: '/api/books/livro-teste/audio/livro-teste-full.mp3',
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
    const [prev, next] = [...page.querySelectorAll('.page-nav button')] as HTMLButtonElement[];
    expect(prev.disabled).toBe(true);
    next.click();
    next.click();
    fixture.detectChanges();
    expect(page.querySelector('.page-img')?.getAttribute('src')).toBe(
      '/api/books/livro-teste/pages/5.png',
    );
    expect(next.disabled).toBe(true);
  });

  it('lists only chapters with audio and opens the player under the row', async () => {
    const { page, fixture } = await render();
    const tracks = page.querySelectorAll('.track:not(.whole)');
    expect(tracks.length).toBe(1);
    const play = tracks[0].querySelector('button') as HTMLButtonElement;
    expect(play.textContent).toContain('Ouvir');
    play.click();
    fixture.detectChanges();
    expect(tracks[0].querySelector('.player audio')?.getAttribute('src')).toBe(
      '/api/books/livro-teste/audio/chapter01.mp3',
    );
    expect(play.textContent).toContain('Fechar player');
    expect(play.getAttribute('aria-expanded')).toBe('true');
    // Pressing again closes the player and brings "Ouvir" back.
    play.click();
    fixture.detectChanges();
    expect(page.querySelector('.player')).toBeNull();
    expect(play.textContent).toContain('Ouvir');
    expect(page.querySelector('a[href$="livro-teste-full.mp3"]')?.getAttribute('download')).toBe(
      'livro_de_teste_completo.mp3',
    );
    expect(tracks[0].querySelector('a')?.getAttribute('download')).toBe('livro_de_teste_capitulo_01.mp3');
  });

  it('chooses a voice and keeps it in the book', async () => {
    const { page, fixture, http } = await render();
    // The book's saved voice is the one shown as chosen.
    const santa = page.querySelectorAll('.voice .choose')[2] as HTMLButtonElement;
    expect(santa.getAttribute('aria-pressed')).toBe('true');
    const dora = page.querySelector('.voice .choose') as HTMLButtonElement;
    dora.click();
    fixture.detectChanges();
    expect(dora.getAttribute('aria-pressed')).toBe('true');
    const req = http.expectOne('/api/books/livro-teste/voice');
    expect(req.request.method).toBe('PUT');
    expect(req.request.body).toEqual({ voice: 'pf_dora', speed: 1 });
    req.flush({ voice: 'pf_dora', speed: 1 });
    fixture.detectChanges();
    expect(page.querySelector('.voice-status')?.textContent).toContain('salvas para este livro');
  });

  it('starts with the voice saved in the book', async () => {
    const { page } = await render('livro-teste', false, { ...BOOK, voice: 'pm_alex', speed: 1.1 });
    const alex = page.querySelectorAll('.voice .choose')[1] as HTMLButtonElement;
    expect(alex.getAttribute('aria-pressed')).toBe('true');
    expect(page.querySelector('.speed')?.textContent).toContain('1.1x');
  });

  it('says when the book does not exist', async () => {
    const { page } = await render('nada', true);
    expect(page.querySelector('[role=alert]')?.textContent).toContain('Livro não encontrado');
  });
});

describe('BookPage writes', () => {
  async function ready() {
    await TestBed.configureTestingModule({
      imports: [BookPage],
      providers: [
        provideRouter([]),
        provideHttpClient(),
        provideHttpClientTesting(),
        { provide: ActivatedRoute, useValue: { paramMap: of(convertToParamMap({ slug: 'livro-teste' })) } },
      ],
    }).compileComponents();
    const fixture = TestBed.createComponent(BookPage);
    const http = TestBed.inject(HttpTestingController);
    fixture.detectChanges();
    const flushBook = () => {
      http.expectOne('/api/books/livro-teste').flush(BOOK);
      http.expectOne('/api/books/livro-teste/chapters').flush(CHAPTERS);
      http.expectOne('/api/books/livro-teste/audio').flush([]);
    };
    flushBook();
    fixture.detectChanges();
    await fixture.whenStable();
    http.expectOne('/api/books/livro-teste/chapters/1/text').flush({ number: 1, text: 'Texto real do capítulo.' });
    await fixture.whenStable();
    fixture.detectChanges();
    return { fixture, http, flushBook, page: fixture.nativeElement as HTMLElement };
  }

  it('extracts the selected chapters and reloads the book', async () => {
    const { fixture, http, flushBook, page } = await ready();
    // Nothing selected: a hint, no buttons that would do nothing.
    expect(page.querySelector('.selection-bar')?.textContent).toContain('Marque capítulos na tabela');
    expect([...page.querySelectorAll('#p02 button')].some((b) => b.textContent?.includes('Extrair'))).toBe(false);
    (page.querySelectorAll('#p02 tbody input[type=checkbox]')[1] as HTMLInputElement).click();
    fixture.detectChanges();
    const extract = [...page.querySelectorAll('#p02 button')].find((b) =>
      b.textContent?.includes('Extrair'),
    ) as HTMLButtonElement;
    expect(extract.disabled).toBe(false);
    // Chapter 2 has no text yet: "Gerar áudio" says why it cannot run.
    expect(page.querySelector('#generate-reason')?.textContent).toContain('extraia o texto primeiro');
    extract.click();
    const req = http.expectOne('/api/books/livro-teste/chapters/extract');
    expect(req.request.body).toEqual({ chapters: [2], overwrite: false });
    req.flush([{ number: 2, status: 'created', words: 10, message: '' }]);
    fixture.detectChanges();
    await fixture.whenStable();
    flushBook();
    fixture.detectChanges();
    await fixture.whenStable();
    http.match(() => true).forEach((r) => r.flush({ number: 2, text: 'Capítulo dois.' }));
    fixture.detectChanges();
    const messages = TestBed.inject(ToastService).toasts().map((t) => t.message);
    expect(messages).toContain('Texto extraído de 1 capítulo(s).');
  });

  it('deletes a chapter audio only after the confirmation', async () => {
    const { fixture, http, page } = await ready();
    const del = page.querySelector('.track .danger-outline') as HTMLButtonElement;
    del.click();
    fixture.detectChanges();
    const dialog = page.querySelector('app-confirm-dialog dialog') as HTMLDialogElement;
    expect(dialog.textContent).toContain('Apagar o áudio de Parte I, capítulo I?');
    // Cancel: nothing is sent.
    (dialog.querySelector('.buttons .btn:not(.danger)') as HTMLButtonElement).click();
    fixture.detectChanges();
    http.expectNone('/api/books/livro-teste/chapters/1/audio');
    expect(page.querySelector('app-confirm-dialog')).toBeNull();
    // Confirm: the audio is deleted and the book reloads.
    del.click();
    fixture.detectChanges();
    (page.querySelector('app-confirm-dialog .danger') as HTMLButtonElement).click();
    const req = http.expectOne('/api/books/livro-teste/chapters/1/audio');
    expect(req.request.method).toBe('DELETE');
    req.flush(null);
    fixture.detectChanges();
    await fixture.whenStable();
    http.match('/api/books/livro-teste/positions').forEach((r) => r.flush([]));
    http.expectOne('/api/books/livro-teste').flush(BOOK);
    http.expectOne('/api/books/livro-teste/chapters').flush(CHAPTERS.map((c) => ({ ...c, audioUrl: null })));
    http.expectOne('/api/books/livro-teste/audio').flush([]);
    const messages = TestBed.inject(ToastService).toasts().map((t) => t.message);
    expect(messages).toContain('Áudio apagado. O livro completo foi refeito.');
  });

  it('marks the chapter in review as reviewed', async () => {
    const { fixture, http, page } = await ready();
    const mark = [...page.querySelectorAll('#p03 button')].find((b) => b.textContent?.includes('Marcar como revisado')) as HTMLButtonElement;
    // Unsaved edits: the button says why it waits.
    const area = page.querySelector('#chapter-text') as HTMLTextAreaElement;
    area.value = 'Outro texto.';
    area.dispatchEvent(new Event('input'));
    fixture.detectChanges();
    expect(mark.disabled).toBe(true);
    expect(page.querySelector('#review-reason')?.textContent).toContain('Salve as alterações');
    area.value = 'Texto real do capítulo.';
    area.dispatchEvent(new Event('input'));
    fixture.detectChanges();
    expect(mark.disabled).toBe(false);
    mark.click();
    const req = http.expectOne('/api/books/livro-teste/chapters/1/review');
    expect(req.request.method).toBe('PUT');
    req.flush({ number: 1, review: 'reviewed' });
    fixture.detectChanges();
    await fixture.whenStable();
    http.match('/api/books/livro-teste/positions').forEach((r) => r.flush([]));
    http.expectOne('/api/books/livro-teste').flush({ ...BOOK, chaptersReviewed: 1 });
    http.expectOne('/api/books/livro-teste/chapters').flush(CHAPTERS.map((c) => (c.number === 1 ? { ...c, review: 'reviewed' } : c)));
    http.expectOne('/api/books/livro-teste/audio').flush([]);
    fixture.detectChanges();
    await fixture.whenStable();
    http.match(() => true).forEach((r) => r.flush({ number: 1, text: 'Texto real do capítulo.' }));
    fixture.detectChanges();
    expect(page.querySelector('#p02 tbody .status')?.textContent).toContain('revisado');
    expect([...page.querySelectorAll('#p03 button')].some((b) => b.textContent?.includes('Desmarcar revisão'))).toBe(true);
  });

  it('changes the review text size and remembers it', async () => {
    localStorage.removeItem('audiobooks.reviewTextSize');
    const { fixture, page } = await ready();
    const area = page.querySelector('#chapter-text') as HTMLTextAreaElement;
    expect(area.style.fontSize).toBe('18px');
    const bigger = [...page.querySelectorAll('.size button')].find((b) => b.textContent?.includes('Aumentar o texto')) as HTMLButtonElement;
    bigger.click();
    fixture.detectChanges();
    expect(area.style.fontSize).toBe('20px');
    expect(localStorage.getItem('audiobooks.reviewTextSize')).toBe('20');
    localStorage.removeItem('audiobooks.reviewTextSize');
  });

  it('saves the edited text', async () => {
    const { fixture, http, flushBook, page } = await ready();
    const area = page.querySelector('#chapter-text') as HTMLTextAreaElement;
    const save = [...page.querySelectorAll('#p03 button')].find((b) => b.textContent?.includes('Salvar')) as HTMLButtonElement;
    expect(save.disabled).toBe(true);
    area.value = 'Texto corrigido.';
    area.dispatchEvent(new Event('input'));
    fixture.detectChanges();
    expect(save.disabled).toBe(false);
    save.click();
    const req = http.expectOne('/api/books/livro-teste/chapters/1/text');
    expect(req.request.method).toBe('PUT');
    expect(req.request.body).toEqual({ text: 'Texto corrigido.' });
    req.flush({ number: 1, words: 2, backup: true });
    fixture.detectChanges();
    await fixture.whenStable();
    flushBook();
    fixture.detectChanges();
    await fixture.whenStable();
    http.match(() => true).forEach((r) => r.flush({ number: 1, text: 'Texto corrigido.' }));
    fixture.detectChanges();
    const messages = TestBed.inject(ToastService).toasts().map((t) => t.message);
    expect(messages).toContain('Texto salvo. A versão anterior foi guardada.');
    expect((page.querySelector('#chapter-text') as HTMLTextAreaElement).value).toBe('Texto corrigido.');
  });
});

describe('BookPage narration', () => {
  it('queues the selected chapters with text and shows the job bar', async () => {
    await TestBed.configureTestingModule({
      imports: [BookPage],
      providers: [
        provideRouter([]),
        provideHttpClient(),
        provideHttpClientTesting(),
        { provide: ActivatedRoute, useValue: { paramMap: of(convertToParamMap({ slug: 'livro-teste' })) } },
      ],
    }).compileComponents();
    const fixture = TestBed.createComponent(BookPage);
    const http = TestBed.inject(HttpTestingController);
    fixture.detectChanges();
    const withText = CHAPTERS.map((c) => (c.number === 2 ? { ...c, hasText: true, words: 5 } : c));
    http.expectOne('/api/books/livro-teste').flush(BOOK);
    http.expectOne('/api/books/livro-teste/chapters').flush(withText);
    http.expectOne('/api/books/livro-teste/audio').flush([]);
    fixture.detectChanges();
    await fixture.whenStable();
    http.match(() => true).forEach((r) => r.flush({ number: 1, text: 'x' }));
    fixture.detectChanges();
    const page: HTMLElement = fixture.nativeElement;
    // Chapter 1 already has audio, chapter 2 has text: only 2 is narrated.
    const boxes = page.querySelectorAll('#p02 tbody input[type=checkbox]');
    (boxes[0] as HTMLInputElement).click();
    fixture.detectChanges();
    const generate = [...page.querySelectorAll('#p02 button')].find((b) => b.textContent?.includes('Gerar')) as HTMLButtonElement;
    expect(generate.disabled).toBe(true);
    expect(page.querySelector('#generate-reason')?.textContent).toContain('já têm áudio');
    (boxes[1] as HTMLInputElement).click();
    fixture.detectChanges();
    expect(page.querySelector('#generate-reason')).toBeNull();
    expect(generate.textContent).toContain('Gerar áudio de 1 capítulo(s)');
    generate.click();
    const req = http.expectOne('/api/jobs');
    expect(req.request.body).toEqual({ kind: 'narrate', book: 'livro-teste', chapters: [2], voice: 'pm_santa', speed: 1 });
    req.flush({
      id: 9, kind: 'narrate', book: 'livro-teste', chapters: [2], voice: 'pm_santa', status: 'running',
      progress: 40, message: 'Capítulo 2: parágrafo 4 de 10', error: '', cancelRequested: false,
      createdAt: '2026-12-22T00:00:00Z', finishedAt: null,
    });
    fixture.detectChanges();
    const bar = page.querySelector('app-job-bar');
    expect(bar?.textContent).toContain('Capítulo 2: parágrafo 4 de 10');
    expect(bar?.textContent).toContain('40%');
    (bar?.querySelector('button') as HTMLButtonElement).click();
    expect(http.expectOne('/api/jobs/9/cancel').request.method).toBe('POST');
  });
});
