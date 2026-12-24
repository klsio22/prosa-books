import { Component } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { Card } from './card';
import { Menu } from './menu';
import { SidePanel } from './side-panel';
import { StatusPill } from './status-pill';

@Component({
  imports: [Card, Menu, SidePanel, StatusPill],
  template: `
    <dialog id="m" popover appMenu from="bottom" aria-label="Menu">itens</dialog>
    <aside id="p" popover appSidePanel heading="Capítulos">lista</aside>
    <section appCard><app-status tone="ok">revisado</app-status></section>
  `,
})
class Host {}

describe('Menu, SidePanel, StatusPill and Card', () => {
  function page(): HTMLElement {
    const fixture = TestBed.createComponent(Host);
    fixture.detectChanges();
    return fixture.nativeElement as HTMLElement;
  }

  it('keeps the native popover and says where the menu hangs', () => {
    const menu = page().querySelector('#m')!;
    expect(menu.hasAttribute('popover')).toBe(true);
    expect(menu.getAttribute('data-from')).toBe('bottom');
  });

  it('names the side panel by its heading and closes it with its button', () => {
    const panel = page().querySelector<HTMLElement>('#p')!;
    expect(panel.getAttribute('aria-label')).toBe('Capítulos');
    expect(panel.querySelector('h2')?.textContent).toBe('Capítulos');
    const hide = vi.fn();
    panel.hidePopover = hide;
    panel.querySelector<HTMLButtonElement>('button[aria-label="Fechar"]')!.click();
    expect(hide).toHaveBeenCalledOnce();
  });

  it('keeps the words of a status', () => {
    const status = page().querySelector('app-status')!;
    expect(status.textContent).toBe('revisado');
    expect(status.getAttribute('data-tone')).toBe('ok');
  });
});
