import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { provideRouter } from '@angular/router';
import { MockupBook } from './book';

describe('MockupBook', () => {
  async function render() {
    await TestBed.configureTestingModule({
      imports: [MockupBook],
      providers: [provideRouter([]), provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();
    const fixture = TestBed.createComponent(MockupBook);
    await fixture.whenStable();
    return fixture;
  }

  it('shows the five numbered panels', async () => {
    const page: HTMLElement = (await render()).nativeElement;
    const titles = [...page.querySelectorAll('section h2')].map((h) => h.textContent?.trim());
    expect(titles.length).toBe(5);
    expect(titles[0]).toContain('01');
    expect(titles[4]).toContain('05');
  });

  it('chooses a voice with the keyboard reachable button', async () => {
    const fixture = await render();
    const page: HTMLElement = fixture.nativeElement;
    const dora = [...page.querySelectorAll('.voice button')].find((b) =>
      b.textContent?.includes('Escolher'),
    ) as HTMLButtonElement;
    dora.click();
    await fixture.whenStable();
    expect(dora.getAttribute('aria-pressed')).toBe('true');
    expect(page.querySelectorAll('.voice.chosen').length).toBe(1);
  });

  it('does not go before the first page of the chapter', async () => {
    const fixture = await render();
    const prev = (fixture.nativeElement as HTMLElement).querySelector('figcaption button') as HTMLButtonElement;
    expect(prev.disabled).toBe(true);
  });
});

describe('MockupBook audio', () => {
  it('enables play and download only for files the API lists', async () => {
    await TestBed.configureTestingModule({
      imports: [MockupBook],
      providers: [provideRouter([]), provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();
    const fixture = TestBed.createComponent(MockupBook);
    const http = TestBed.inject(HttpTestingController);
    fixture.detectChanges();
    http.expectOne('/api/books/o-idiota/audio').flush([
      { name: 'capitulo01.mp3', kind: 'chapter', size: 1, url: '/api/books/o-idiota/audio/capitulo01.mp3' },
    ]);
    await fixture.whenStable();
    fixture.detectChanges();
    const page: HTMLElement = fixture.nativeElement;
    const link = page.querySelector('.track a[download]') as HTMLAnchorElement;
    expect(link.getAttribute('href')).toBe('/api/books/o-idiota/audio/capitulo01.mp3');
    (page.querySelector('.track button:not([disabled])') as HTMLButtonElement).click();
    await fixture.whenStable();
    fixture.detectChanges();
    expect(page.querySelector('.player audio')?.getAttribute('src')).toBe('/api/books/o-idiota/audio/capitulo01.mp3');
    // No full book file listed: its download stays disabled.
    const fullBook = [...page.querySelectorAll('button')].find((b) => b.textContent?.includes('Baixar livro completo'));
    expect(fullBook?.disabled).toBe(true);
    http.verify();
  });
});
