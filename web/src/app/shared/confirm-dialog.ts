import { Component, ElementRef, afterNextRender, input, output, viewChild } from '@angular/core';
import { STRINGS } from '../strings';
import { Button } from './button';

/**
 * Confirmation before a destructive action (spec 025, skill ux-accessibility): native modal
 * <dialog>, focus on the safe button, Escape cancels, focus goes back to where it was.
 * Render it with @if when a confirmation is needed; it opens itself.
 */
@Component({
  selector: 'app-confirm-dialog',
  imports: [Button],
  template: `
    <dialog
      #dialog
      aria-labelledby="confirm-title"
      aria-describedby="confirm-message"
      (cancel)="close(false, $event)"
    >
      <h2 id="confirm-title">{{ title() }}</h2>
      <p id="confirm-message">{{ message() }}</p>
      <div class="buttons">
        <button #safe type="button" appButton (click)="close(false)">{{ text.cancel }}</button>
        <button type="button" appButton variant="danger" (click)="close(true)">{{ confirmLabel() }}</button>
      </div>
    </dialog>
  `,
  styles: `
    dialog {
      max-width: min(32rem, calc(100vw - 2rem));
      padding: 1.25rem 1.5rem;
      color: var(--fg);
      background: var(--panel);
      border: 2px solid var(--fg);
      border-radius: 0.75rem;
      box-shadow: 5px 5px 0 var(--fg);
    }
    dialog::backdrop {
      background: rgb(0 0 0 / 0.45);
    }
    h2 {
      margin: 0 0 0.5rem;
      font-size: 1.25rem;
    }
    p {
      margin: 0 0 1.25rem;
      line-height: 1.5;
    }
    .buttons {
      display: flex;
      flex-wrap: wrap;
      justify-content: flex-end;
      gap: 0.75rem;
    }
  `,
})
export class ConfirmDialog {
  readonly title = input.required<string>();
  readonly message = input.required<string>();
  readonly confirmLabel = input.required<string>();
  readonly done = output<boolean>();

  protected readonly text = STRINGS.dialog;
  private readonly dialog = viewChild.required<ElementRef<HTMLDialogElement>>('dialog');
  private readonly safe = viewChild.required('safe', { read: ElementRef<HTMLButtonElement> });
  private returnTo: HTMLElement | null = null;

  constructor() {
    afterNextRender(() => {
      this.returnTo = document.activeElement instanceof HTMLElement ? document.activeElement : null;
      const dialog = this.dialog().nativeElement;
      // showModal is missing in some test environments; the dialog still renders open there.
      if (typeof dialog.showModal === 'function') {
        dialog.showModal();
      } else {
        dialog.setAttribute('open', '');
      }
      this.safe().nativeElement.focus();
    });
  }

  protected close(confirmed: boolean, event?: Event): void {
    event?.preventDefault();
    const dialog = this.dialog().nativeElement;
    if (typeof dialog.close === 'function') {
      dialog.close();
    }
    this.returnTo?.focus();
    this.done.emit(confirmed);
  }
}
