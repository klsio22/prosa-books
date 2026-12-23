import { TestBed } from '@angular/core/testing';
import { TextSizeService } from '../core/text-size.service';
import { TextSize } from './text-size';

describe('TextSize', () => {
  beforeEach(() => localStorage.removeItem('audiobooks.textSize'));
  afterEach(() => (document.documentElement.style.fontSize = ''));

  it('starts at 18 px and changes the size of the whole app in steps', async () => {
    const fixture = TestBed.createComponent(TextSize);
    fixture.detectChanges();
    await fixture.whenStable();
    const page = fixture.nativeElement as HTMLElement;
    const [smaller, larger] = Array.from(page.querySelectorAll('button'));
    expect(page.querySelector('output')?.textContent).toContain('18 px');
    expect(document.documentElement.style.fontSize).toBe('112.5%');

    larger.click();
    larger.click();
    fixture.detectChanges();
    await fixture.whenStable();
    expect(page.querySelector('output')?.textContent).toContain('22 px');
    expect(larger.disabled).toBe(true);
    expect(document.documentElement.style.fontSize).toBe('137.5%');
    expect(localStorage.getItem('audiobooks.textSize')).toBe('22');

    for (let i = 0; i < 3; i++) smaller.click();
    fixture.detectChanges();
    await fixture.whenStable();
    expect(smaller.disabled).toBe(true);
    expect(TestBed.inject(TextSizeService).size()).toBe(16);
  });

  it('uses the saved size and ignores a bad one', () => {
    localStorage.setItem('audiobooks.textSize', '20');
    expect(TestBed.inject(TextSizeService).size()).toBe(20);
    TestBed.resetTestingModule();
    localStorage.setItem('audiobooks.textSize', '99');
    expect(TestBed.inject(TextSizeService).size()).toBe(18);
  });
});
