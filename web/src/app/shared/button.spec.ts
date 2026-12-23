import { Component, signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { BackLink } from './back-link';
import { Button } from './button';
import { ChoiceGroup, ChoiceOption } from './choice-group';
import { Stepper } from './stepper';

@Component({
  imports: [Button, BackLink, ChoiceGroup, Stepper],
  template: `
    <button type="button" appButton class="plain" (click)="clicks.set(clicks() + 1)">Salvar</button>
    <button type="button" appButton variant="primary" size="sm" class="main">Ler</button>
    <button type="button" appButton variant="ghost" icon class="close" aria-label="Fechar">✕</button>
    <button type="button" appButton class="off" disabled>Parado</button>
    <app-back-link compact label="Voltar à biblioteca" />
    <app-choice-group label="Fonte" [options]="fonts" [value]="font()" (chosen)="font.set($event)" />
    <app-stepper
      label="Tamanho"
      [value]="size() + ' px'"
      [canDown]="size() > 16"
      [canUp]="size() < 20"
      downLabel="Diminuir"
      upLabel="Aumentar"
      (stepped)="size.set(size() + $event * 2)"
    />
  `,
})
class Host {
  readonly clicks = signal(0);
  readonly font = signal('serif');
  readonly size = signal(18);
  readonly fonts: readonly ChoiceOption<string>[] = [
    { value: 'serif', label: 'Com serifa' },
    { value: 'sans', label: 'Sem serifa' },
  ];
}

async function render() {
  TestBed.configureTestingModule({ providers: [provideRouter([])] });
  const fixture = TestBed.createComponent(Host);
  fixture.detectChanges();
  await fixture.whenStable();
  return { fixture, page: fixture.nativeElement as HTMLElement, host: fixture.componentInstance };
}

describe('shared UI components (spec 028)', () => {
  it('keeps the native button and marks its variant, size and icon shape', async () => {
    const { fixture, page, host } = await render();
    const plain = page.querySelector('.plain') as HTMLButtonElement;
    expect(plain.classList).toContain('app-btn');
    expect(plain.dataset['variant']).toBe('secondary');
    expect(plain.dataset['size']).toBe('md');
    plain.click();
    fixture.detectChanges();
    expect(host.clicks()).toBe(1);

    const main = page.querySelector('.main') as HTMLElement;
    expect(main.dataset['variant']).toBe('primary');
    expect(main.dataset['size']).toBe('sm');

    const close = page.querySelector('.close') as HTMLElement;
    expect(close.classList).toContain('icon');
    expect(close.getAttribute('aria-label')).toBe('Fechar');

    expect((page.querySelector('.off') as HTMLButtonElement).disabled).toBe(true);
  });

  it('draws the way back as a link with its words', async () => {
    const { page } = await render();
    const back = page.querySelector('app-back-link a') as HTMLAnchorElement;
    expect(back.getAttribute('href')).toBe('/');
    expect(back.classList).toContain('app-btn');
    expect(back.textContent?.trim()).toBe('Voltar à biblioteca');
  });

  it('offers one choice with real radio inputs in a named group', async () => {
    const { fixture, page, host } = await render();
    const group = page.querySelector('app-choice-group fieldset') as HTMLFieldSetElement;
    expect(group.querySelector('legend')?.textContent).toContain('Fonte');
    const radios = Array.from(group.querySelectorAll<HTMLInputElement>('input[type=radio]'));
    expect(radios.map((r) => r.checked)).toEqual([true, false]);
    expect(radios[0].name).toBe(radios[1].name);

    radios[1].click();
    fixture.detectChanges();
    await fixture.whenStable();
    expect(host.font()).toBe('sans');
    expect(radios.map((r) => r.checked)).toEqual([false, true]);
  });

  it('steps a value and stops at its limits', async () => {
    const { fixture, page, host } = await render();
    const stepper = page.querySelector('app-stepper fieldset') as HTMLFieldSetElement;
    const [down, up] = Array.from(stepper.querySelectorAll('button'));
    expect(stepper.querySelector('output')?.textContent).toContain('18 px');
    expect(up.textContent).toContain('Aumentar');

    up.click();
    fixture.detectChanges();
    await fixture.whenStable();
    expect(host.size()).toBe(20);
    expect(up.disabled).toBe(true);

    down.click();
    down.click();
    fixture.detectChanges();
    await fixture.whenStable();
    expect(host.size()).toBe(16);
    expect(down.disabled).toBe(true);
  });
});
