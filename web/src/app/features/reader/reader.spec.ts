import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { ActivatedRoute, convertToParamMap, provideRouter } from '@angular/router';
import { of } from 'rxjs';
import { JobsService } from '../../core/jobs.service';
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
  // The last chapter opened is kept in localStorage: every test starts without it.
  beforeEach(() => localStorage.removeItem('audiobooks.reading.livro-teste'));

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
    http.expectOne('/api/books/livro-teste/reading').flush(null);
    http.expectOne('/api/books/livro-teste/positions').flush([]);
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

  it('remembers the chapter opened and comes back to it', async () => {
    const { fixture, http, page } = await render();
    (page.querySelectorAll('#chapters-panel .chapter')[1] as HTMLButtonElement).click();
    fixture.detectChanges();
    const save = http.expectOne((r) => r.method === 'PUT' && r.url === '/api/books/livro-teste/reading');
    expect(save.request.body).toEqual({ chapter: 2, paragraph: 0 });
    expect(JSON.parse(localStorage.getItem('audiobooks.reading.livro-teste') ?? '{}').chapter).toBe(2);
    // Opened again: the saved chapter comes first, not the first chapter with text.
    TestBed.resetTestingModule();
    await TestBed.configureTestingModule({
      imports: [Reader],
      providers: [
        provideRouter([]),
        provideHttpClient(),
        provideHttpClientTesting(),
        { provide: ActivatedRoute, useValue: { paramMap: of(convertToParamMap({ slug: 'livro-teste' })) } },
      ],
    }).compileComponents();
    const again = TestBed.createComponent(Reader);
    const http2 = TestBed.inject(HttpTestingController);
    again.detectChanges();
    http2.expectOne('/api/books/livro-teste').flush(BOOK);
    http2.expectOne('/api/books/livro-teste/chapters').flush([chapter(1, true), chapter(2, true)]);
    http2.expectOne('/api/books/livro-teste/audio').flush([]);
    http2.expectOne('/api/books/livro-teste/reading').flush(null);
    http2.expectOne('/api/books/livro-teste/positions').flush([]);
    again.detectChanges();
    await again.whenStable();
    http2.expectOne('/api/books/livro-teste/chapters/2/text').flush({ number: 2, text: 'Capítulo dois.' });
    await again.whenStable();
    again.detectChanges();
    expect((again.nativeElement as HTMLElement).querySelector('.flow p')?.textContent).toBe('Capítulo dois.');
  });

  it('resumes the chapter audio where it stopped (spec 023)', async () => {
    localStorage.removeItem('audiobooks.position.livro-teste/chapter01.mp3');
    await TestBed.configureTestingModule({
      imports: [Reader],
      providers: [
        provideRouter([]),
        provideHttpClient(),
        provideHttpClientTesting(),
        { provide: ActivatedRoute, useValue: { paramMap: of(convertToParamMap({ slug: 'livro-teste' })) } },
      ],
    }).compileComponents();
    const fixture = TestBed.createComponent(Reader);
    const http = TestBed.inject(HttpTestingController);
    fixture.detectChanges();
    const withAudio = {
      ...chapter(1, true),
      audioUrl: '/api/books/livro-teste/audio/chapter01.mp3',
      audioSeconds: 600,
    };
    http.expectOne('/api/books/livro-teste').flush(BOOK);
    http.expectOne('/api/books/livro-teste/chapters').flush([withAudio, chapter(2, false)]);
    http.expectOne('/api/books/livro-teste/audio').flush([]);
    http.expectOne('/api/books/livro-teste/reading').flush(null);
    http.expectOne('/api/books/livro-teste/positions').flush([
      { file: 'chapter01.mp3', positionSeconds: 125, durationSeconds: 600, updatedAt: '2026-12-22T10:00:00Z' },
    ]);
    fixture.detectChanges();
    await fixture.whenStable();
    http.expectOne('/api/books/livro-teste/chapters/1/text').flush({ number: 1, text: 'Um texto.' });
    await fixture.whenStable();
    fixture.detectChanges();
    const page = fixture.nativeElement as HTMLElement;
    const play = page.querySelector('.play') as HTMLButtonElement;
    expect(play.textContent).toContain('Retomar de onde parou');
    expect(play.textContent).toContain('2 min 05 s');
    const fromStart = [...page.querySelectorAll('.audio-bar button')].find((b) =>
      b.textContent?.includes('Ouvir do início'),
    );
    expect(fromStart).toBeTruthy();
    play.click();
    fixture.detectChanges();
    // The saved second goes to the player, which seeks there when the file loads.
    const audio = page.querySelector('audio') as HTMLAudioElement;
    Object.defineProperty(audio, 'duration', { value: 600 });
    audio.dispatchEvent(new Event('loadedmetadata'));
    expect(audio.currentTime).toBe(125);
  });

  it('lifts the chapters button above the job bar while a job runs', async () => {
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
    http.expectOne('/api/books/livro-teste/chapters').flush([chapter(1, true)]);
    http.expectOne('/api/books/livro-teste/audio').flush([]);
    http.expectOne('/api/books/livro-teste/reading').flush(null);
    http.expectOne('/api/books/livro-teste/positions').flush([]);
    fixture.detectChanges();
    await fixture.whenStable();
    http.expectOne('/api/books/livro-teste/chapters/1/text').flush({ number: 1, text: 'Um texto.' });
    await fixture.whenStable();
    fixture.detectChanges();
    const page = fixture.nativeElement as HTMLElement;
    const fab = page.querySelector('.fab') as HTMLElement;
    expect(fab.style.getPropertyValue('--lift')).toBe('0rem');
    TestBed.inject(JobsService).jobs.set([
      {
        id: 1,
        kind: 'narrate',
        book: 'livro-teste',
        chapters: [1],
        voice: 'pm_santa',
        status: 'running',
        progress: 25,
        message: 'Capítulo 1: parágrafo 2 de 8',
        error: '',
        cancelRequested: false,
        createdAt: '2026-12-23T10:00:00Z',
        finishedAt: null,
      },
    ]);
    fixture.detectChanges();
    expect(page.querySelector('app-job-bar')).toBeTruthy();
    expect(fab.style.getPropertyValue('--lift')).toBe('4.75rem');
    expect((page.querySelector('#chapters-panel') as HTMLElement).style.getPropertyValue('--lift')).toBe('4.75rem');
  });

  it('prepares read along for a chapter with audio and no timing', async () => {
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
      { size: 'medium', ready: false },
    ]);
    const withAudio = {
      ...chapter(1, true),
      audioUrl: '/api/books/livro-teste/audio/chapter01.mp3',
      audioSeconds: 60,
    };
    http.expectOne('/api/books/livro-teste').flush(BOOK);
    http.expectOne('/api/books/livro-teste/chapters').flush([withAudio, chapter(2, false)]);
    http.expectOne('/api/books/livro-teste/audio').flush([]);
    http.expectOne('/api/books/livro-teste/reading').flush(null);
    http.expectOne('/api/books/livro-teste/positions').flush([]);
    fixture.detectChanges();
    await fixture.whenStable();
    http
      .expectOne('/api/books/livro-teste/chapters/1/text')
      .flush({ number: 1, text: 'Um texto.' });
    await fixture.whenStable();
    fixture.detectChanges();
    const page = fixture.nativeElement as HTMLElement;
    // No model picker and no check report any more (owner, 2026-12-22).
    expect(page.querySelector('#whisper-model')).toBeNull();
    expect(page.querySelector('#check-panel')).toBeNull();
    const run = [...page.querySelectorAll('.audio-bar button')].find((b) =>
      b.textContent?.includes('Preparar o acompanhamento da leitura'),
    ) as HTMLButtonElement;
    run.click();
    const req = http.expectOne('/api/jobs');
    expect(req.request.body).toEqual({ kind: 'check', book: 'livro-teste', chapters: [1] });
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
    http.expectOne('/api/books/livro-teste/reading').flush(null);
    http.expectOne('/api/books/livro-teste/positions').flush([]);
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
    // Before the player has jumped to where it starts, its time (0 for a moment) is ignored:
    // following it would turn to the first page and back.
    audio.dispatchEvent(new Event('timeupdate'));
    fixture.detectChanges();
    expect(page.querySelector('.sent.now')).toBeNull();
    audio.dispatchEvent(new Event('loadedmetadata'));
    await new Promise((resolve) => setTimeout(resolve));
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
