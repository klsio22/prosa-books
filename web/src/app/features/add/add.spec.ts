import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { Router, provideRouter } from '@angular/router';
import { ToastService } from '../../core/toast.service';
import { AddBook } from './add';

const PDF = {
  id: 'a'.repeat(32),
  kind: 'pdf-text',
  title: 'Meu livro',
  author: 'Ana',
  pages: 20,
  origin: 'outline',
  chapters: [
    { title: 'Prólogo', part: 1, firstPage: 1, lastPage: 4, item: null, words: null },
    { title: 'Capítulo I', part: 1, firstPage: 5, lastPage: 20, item: null, words: null },
  ],
};

describe('AddBook', () => {
  async function render() {
    await TestBed.configureTestingModule({
      imports: [AddBook],
      providers: [provideRouter([]), provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();
    const fixture = TestBed.createComponent(AddBook);
    fixture.detectChanges();
    const http = TestBed.inject(HttpTestingController);
    const page = fixture.nativeElement as HTMLElement;
    const settle = async () => {
      await fixture.whenStable();
      fixture.detectChanges();
    };
    const send = async (name = 'livro_bom.pdf') => {
      const input = page.querySelector<HTMLInputElement>('input[type=file]')!;
      Object.defineProperty(input, 'files', { configurable: true, value: [new File(['x'], name)] });
      input.dispatchEvent(new Event('change'));
      await settle();
      return http.expectOne('/api/uploads');
    };
    const type = async (selector: string, value: string, index = 0) => {
      const input = page.querySelectorAll<HTMLInputElement>(selector)[index];
      input.value = value;
      input.dispatchEvent(new Event('input'));
      await settle();
    };
    const save = () => page.querySelector<HTMLButtonElement>('button[type=submit]')!;
    return { fixture, http, page, settle, send, type, save };
  }

  it('shows what was found and adds the corrected book', async () => {
    const t = await render();
    const navigate = vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
    (await t.send()).flush(PDF);
    await t.settle();
    expect(t.page.querySelector<HTMLInputElement>('[name=title]')!.value).toBe('Meu livro');
    expect(t.page.querySelectorAll('tbody tr').length).toBe(2);
    expect(t.page.querySelector('.preview img')?.getAttribute('src')).toBe(`/api/uploads/${PDF.id}/pages/1.png`);

    await t.type('td input[type=number]', '2', 1); // first page of the first chapter
    expect(t.page.querySelector('.preview img')?.getAttribute('src')).toContain('/pages/2.png');
    t.save().click();
    const create = t.http.expectOne('/api/books');
    expect(create.request.body.chapters[0]).toEqual({
      title: 'Prólogo',
      part: 1,
      firstPage: 2,
      lastPage: 4,
      item: null,
    });
    create.flush({ slug: 'meu-livro', chapters: 2 });
    const extract = t.http.expectOne('/api/books/meu-livro/chapters/extract');
    expect(extract.request.body).toEqual({ chapters: [1, 2], overwrite: false });
    extract.flush([
      { number: 1, status: 'created', words: 9, message: '' },
      { number: 2, status: 'created', words: 9, message: '' },
    ]);
    expect(navigate).toHaveBeenCalledWith(['/ler', 'meu-livro']);
    t.fixture.destroy();
    t.http.verify(); // a file that became a book is not discarded
  });

  it('says what to correct before the book can be added', async () => {
    const t = await render();
    (await t.send()).flush(PDF);
    await t.settle();
    expect(t.save().disabled).toBe(false);
    await t.type('td input[type=number]', '99', 2);
    expect(t.save().disabled).toBe(true);
    expect(t.page.querySelector('#problem')?.textContent).toContain('páginas do capítulo 1');
    await t.type('td input[type=number]', '4', 2);
    await t.type('[name=title]', ' ');
    expect(t.page.querySelector('#problem')?.textContent).toContain('título do livro');
  });

  it('warns when some chapter ends without text', async () => {
    const t = await render();
    vi.spyOn(TestBed.inject(Router), 'navigate').mockResolvedValue(true);
    const show = vi.spyOn(TestBed.inject(ToastService), 'show');
    (await t.send()).flush(PDF);
    await t.settle();
    t.save().click();
    t.http.expectOne('/api/books').flush({ slug: 'x', chapters: 2 });
    t.http
      .expectOne('/api/books/x/chapters/extract')
      .flush([{ number: 1, status: 'failed', words: null, message: '' }]);
    expect(show).toHaveBeenCalledWith('warning', expect.stringContaining('1 capítulo(s) ficaram sem texto'));
  });

  it('lists an EPUB without pages', async () => {
    const t = await render();
    const chapters = [{ title: 'Um', part: 1, firstPage: null, lastPage: null, item: 0, words: 1200 }];
    (await t.send('a.epub')).flush({ ...PDF, kind: 'epub', title: '', pages: 0, origin: 'contents', chapters });
    await t.settle();
    expect(t.page.querySelector('.preview')).toBeNull();
    expect(t.page.querySelector('tbody')?.textContent).toContain('1200');
    expect(t.page.querySelector<HTMLInputElement>('[name=title]')!.value).toBe('a');
    expect(t.save().disabled).toBe(false);
  });

  it('shows the message of the server, and a scanned PDF cannot be added yet', async () => {
    const t = await render();
    (await t.send()).flush({ detail: 'Este EPUB está protegido (DRM).' }, { status: 422, statusText: 'x' });
    await t.settle();
    expect(t.page.querySelector('[role=alert]')?.textContent).toContain('DRM');
    (await t.send()).flush({ ...PDF, kind: 'pdf-scan', chapters: [] });
    await t.settle();
    expect(t.page.querySelector('[role=alert]')?.textContent).toContain('escaneado');
    expect(t.page.querySelector('button[type=submit]')).toBeNull();
    // Leaving deletes the file that was sent.
    t.fixture.destroy();
    expect(t.http.expectOne(`/api/uploads/${PDF.id}`).request.method).toBe('DELETE');
  });
});
