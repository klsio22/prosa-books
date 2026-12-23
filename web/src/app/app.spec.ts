import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { App } from './app';
import { STRINGS } from './strings';

describe('App', () => {
  let http: HttpTestingController;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [App],
      providers: [provideRouter([]), provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  async function renderWith(respond: (h: HttpTestingController) => void) {
    const fixture = TestBed.createComponent(App);
    fixture.detectChanges();
    respond(http);
    await fixture.whenStable();
    fixture.detectChanges();
    return fixture.nativeElement as HTMLElement;
  }

  const ok = (h: HttpTestingController) =>
    h.expectOne('/api/health').flush({ status: 'ok', database: 'ok', version: '0.1.0' });

  it('shows the app name', async () => {
    const page = await renderWith(ok);
    expect(page.querySelector('header .brand')?.textContent).toContain(STRINGS.appName);
  });

  it('shows a passing health check only as a green dot, with no toast', async () => {
    const page = await renderWith(ok);
    expect(page.querySelector('.toast')).toBeNull();
    expect(page.querySelector('.health')?.classList).toContain('health-ok');
  });

  it('keeps an alert with a retry button when the server is unreachable', async () => {
    const page = await renderWith((h) =>
      h.expectOne('/api/health').flush('down', { status: 502, statusText: 'Bad Gateway' }),
    );
    const alert = page.querySelector('[role=alert]');
    expect(alert?.textContent).toContain(STRINGS.healthError);
    expect(alert?.textContent).toContain(STRINGS.retryNow);
    expect(page.querySelector('.health')?.classList).toContain('health-error');
  });

  it('retries on demand and says the connection is back', async () => {
    const fixture = TestBed.createComponent(App);
    fixture.detectChanges();
    http.expectOne('/api/health').flush('down', { status: 502, statusText: 'Bad Gateway' });
    await fixture.whenStable();
    fixture.detectChanges();
    const page = fixture.nativeElement as HTMLElement;
    (page.querySelector('[role=alert] .app-btn') as HTMLButtonElement).click();
    ok(http);
    await fixture.whenStable();
    fixture.detectChanges();
    expect(page.querySelector('[role=alert]')).toBeNull();
    expect(page.querySelector('.toast[role=status], app-toast-stack [role=status]')?.textContent).toContain(STRINGS.healthBack);
  });
});
