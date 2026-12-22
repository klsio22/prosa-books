import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { ActivatedRoute, convertToParamMap, provideRouter } from '@angular/router';
import { of } from 'rxjs';
import { Reader } from './reader';

const BOOK = {
  slug: 'livro-teste',
  title: 'Livro de teste',
  author: 'Autora',
  kind: 'pdf-text',
  pages: 30,
  chapters: 2,
  chaptersWithText: 1,
  chaptersWithAudio: 0,
  chaptersReviewed: 0,
  voice: 'pf_dora',
  speed: 1,
  words: 7,
  audioSeconds: 0,
};
const chapter = (number: number, hasText: boolean) => ({
  number,
  part: 1,
  chapter: number === 1 ? 'I' : 'II',
  firstPage: number,
  lastPage: number,
  words: hasText ? 7 : null,
  hasText,
  audioSeconds: null,
  audioUrl: null,
  downloadName: null,
  review: 'none',
});

describe('Reader', () => {
  async function render() {
    await TestBed.configureTestingModule({
      imports: [Reader],
      providers: [
        provideRouter([]),
        provideHttpClient(),
        provideHttpClientTesting(),
        {
          provide: ActivatedRoute,
          useValue: { paramMap: of(convertToParamMap({ slug: 'livro-teste' })) },
        },
      ],
    }).compileComponents();
    const fixture = TestBed.createComponent(Reader);
    const http = TestBed.inject(HttpTestingController);
    fixture.detectChanges();
    http.expectOne('/api/books/livro-teste').flush(BOOK);
    http.expectOne('/api/books/livro-teste/chapters').flush([chapter(1, true), chapter(2, false)]);
    http.expectOne('/api/books/livro-teste/audio').flush([]);
    fixture.detectChanges();
    await fixture.whenStable();
    http
      .expectOne('/api/books/livro-teste/chapters/1/text')
      .flush({ number: 1, text: 'Primeiro parágrafo.\nSegundo parágrafo.' });
    await fixture.whenStable();
    fixture.detectChanges();
    return { fixture, http, page: fixture.nativeElement as HTMLElement };
  }

  it('opens the first chapter with text as a book, with the saved voice', async () => {
    const { page } = await render();
    expect(page.querySelector('.bar .title')?.textContent).toContain('Livro de teste');
    expect([...page.querySelectorAll('.flow p')].map((p) => p.textContent)).toEqual([
      'Primeiro parágrafo.',
      'Segundo parágrafo.',
    ]);
    expect((page.querySelector('.voice-pick select') as HTMLSelectElement).value).toBe('pf_dora');
    expect(page.querySelector('.audio-bar')?.textContent).toContain('Gerar o áudio deste capítulo');
  });

  it('lists the chapters in the side panel and offers to extract a chapter without text', async () => {
    const { fixture, http, page } = await render();
    const buttons = page.querySelectorAll('#chapters-panel .chapter');
    expect(buttons.length).toBe(2);
    (buttons[1] as HTMLButtonElement).click();
    fixture.detectChanges();
    await fixture.whenStable();
    const extract = page.querySelector('.empty button') as HTMLButtonElement;
    expect(extract.textContent).toContain('Extrair o texto deste capítulo');
    extract.click();
    expect(http.expectOne('/api/books/livro-teste/chapters/extract').request.body).toEqual({
      chapters: [2],
      overwrite: false,
    });
  });

  it('checks a chapter with the chosen Whisper model and shows the report', async () => {
    await TestBed.configureTestingModule({
      imports: [Reader],
      providers: [
        provideRouter([]),
        provideHttpClient(),
        provideHttpClientTesting(),
        {
          provide: ActivatedRoute,
          useValue: { paramMap: of(convertToParamMap({ slug: 'livro-teste' })) },
        },
      ],
    }).compileComponents();
    const fixture = TestBed.createComponent(Reader);
    const http = TestBed.inject(HttpTestingController);
    fixture.detectChanges();
    http.expectOne('/api/whisper-models').flush([
      { size: 'small', ready: true },
      { size: 'medium', ready: true },
    ]);
    const withAudio = {
      ...chapter(1, true),
      audioUrl: '/api/books/livro-teste/audio/chapter01.mp3',
      audioSeconds: 60,
      checkIssues: 1,
    };
    http.expectOne('/api/books/livro-teste').flush(BOOK);
    http.expectOne('/api/books/livro-teste/chapters').flush([withAudio, chapter(2, false)]);
    http.expectOne('/api/books/livro-teste/audio').flush([]);
    fixture.detectChanges();
    await fixture.whenStable();
    http
      .expectOne('/api/books/livro-teste/chapters/1/text')
      .flush({ number: 1, text: 'Um texto.' });
    await fixture.whenStable();
    fixture.detectChanges();
    const page = fixture.nativeElement as HTMLElement;
    // Medium is the default; the owner can pick small.
    const select = page.querySelector('#whisper-model') as HTMLSelectElement;
    expect(select.value).toBe('medium');
    select.value = 'small';
    select.dispatchEvent(new Event('change'));
    fixture.detectChanges();
    const run = [...page.querySelectorAll('.audio-bar button')].find((b) =>
      b.textContent?.includes('Conferir com o Whisper'),
    ) as HTMLButtonElement;
    run.click();
    const req = http.expectOne('/api/jobs');
    expect(req.request.body).toEqual({
      kind: 'check',
      book: 'livro-teste',
      chapters: [1],
      model: 'small',
    });
    // The report of the earlier check.
    const see = [...page.querySelectorAll('.audio-bar button')].find((b) =>
      b.textContent?.includes('Conferência: 1'),
    ) as HTMLButtonElement;
    see.click();
    http.expectOne('/api/books/livro-teste/chapters/1/check').flush({
      model: 'medium',
      words: 3,
      heard: 2,
      matched: 2,
      issues: [{ kind: 'missing', text: 'texto', heard: '', start: 12.3, sentence: 0 }],
    });
    fixture.detectChanges();
    const panel = page.querySelector('#check-panel') as HTMLElement;
    expect(panel.textContent).toContain('2 de 3 palavras conferem (Whisper medium).');
    expect(panel.textContent).toContain('Falta no áudio');
    expect(panel.textContent).toContain('texto');
  });

  it('marks the sentence being read and plays from a clicked sentence', async () => {
    await TestBed.configureTestingModule({
      imports: [Reader],
      providers: [
        provideRouter([]),
        provideHttpClient(),
        provideHttpClientTesting(),
        {
          provide: ActivatedRoute,
          useValue: { paramMap: of(convertToParamMap({ slug: 'livro-teste' })) },
        },
      ],
    }).compileComponents();
    const fixture = TestBed.createComponent(Reader);
    const http = TestBed.inject(HttpTestingController);
    fixture.detectChanges();
    const timed = {
      ...chapter(1, true),
      audioUrl: '/api/books/livro-teste/audio/chapter01.mp3',
      audioSeconds: 10,
      hasTiming: true,
    };
    http.expectOne('/api/books/livro-teste').flush(BOOK);
    http.expectOne('/api/books/livro-teste/chapters').flush([timed]);
    http.expectOne('/api/books/livro-teste/audio').flush([]);
    fixture.detectChanges();
    await fixture.whenStable();
    http
      .expectOne('/api/books/livro-teste/chapters/1/text')
      .flush({ number: 1, text: 'Um. Dois.' });
    http.expectOne('/api/books/livro-teste/chapters/1/timing').flush({
      sentences: [
        { p: 0, s: 0, text: 'Um.', start: 0, end: 2 },
        { p: 0, s: 1, text: 'Dois.', start: 2, end: 5 },
      ],
    });
    await fixture.whenStable();
    fixture.detectChanges();
    const page = fixture.nativeElement as HTMLElement;
    const sentences = page.querySelectorAll('.sent');
    expect([...sentences].map((s) => s.textContent)).toEqual(['Um.', 'Dois.']);
    // Clicking the second sentence opens the player; at 3 s the second sentence is being read.
    (sentences[1] as HTMLElement).click();
    fixture.detectChanges();
    const audio = page.querySelector('audio') as HTMLAudioElement;
    expect(audio).toBeTruthy();
    Object.defineProperty(audio, 'currentTime', { value: 3, configurable: true });
    audio.dispatchEvent(new Event('timeupdate'));
    fixture.detectChanges();
    expect(sentences[0].classList).toContain('read');
    expect(sentences[1].classList).toContain('now');
    expect(page.querySelector('.follow input')).toBeTruthy();
  });

  it('filters the chapter list', async () => {
    const { fixture, page } = await render();
    const search = page.querySelector('#chapters-panel .search') as HTMLInputElement;
    search.value = 'capitulo ii';
    search.dispatchEvent(new Event('input'));
    fixture.detectChanges();
    expect(
      [...page.querySelectorAll('#chapters-panel .chapter')].map((b) => b.textContent?.trim()),
    ).toEqual([expect.stringContaining('capítulo II')]);
  });
});
