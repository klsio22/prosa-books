# 028: Shared UI components (buttons first)

Status: IN PROGRESS (2026-12-23). T1 to T4 merged (PR 23); T6 built on branch `feat/add-book`, uncommitted; the owner reviews (T5).
Depends on: 022 (Angular app), 025 (usability and accessibility), 027 (reader style)
Where to run: `web/src/app/shared/` (components), every page that uses them

## Context
- Before this spec the app had about 45 buttons and button-like links made seven ways: the global `.btn` family (2 px black border, hard 3 px shadow, `small`, `primary`, `danger`, `danger-outline`), the reader's `.icon-btn` and `.fab`, the settings page `.back`, the app bar `.tool`, the toast `.close` and the page turn `.turn`. Each page also overrode `.btn` in its own CSS (soft pills in the reader dock, the settings page and the bookcase), so the same action looked different on each page.
- The owner (2026-12-22): "every button in the system must be a component"; "everything that repeats on the page can become a component". The reader and the settings page should use the same back button.
- The IDE's SonarQube showed 22 warnings in the same templates (output named like a DOM event, ARIA roles where a native element exists).

## Goal
One shared component per repeated control, used everywhere, so a change to the look happens in one place and every button behaves the same (size, focus, disabled, chosen state, reduced motion).

## Out of scope
- Chapter rows in the reader's chapter list, the "+ Adicionar livro" card of the bookcase and the page turn hit areas stay page specific (they are list rows or cards, not buttons in the bar sense); the page turn arrows do use the button.
- Panels, menus (popover windows) and status pills as components: next step (T6).

## Owner decisions
- D1 (2026-12-22): componentize every button, then everything that repeats. Go on top of the other chat's uncommitted work in the same files.
- D2 (2026-12-22, from the owner's screenshots): the soft pill look of the reader dock and the settings back button is the look of the app.

## Proposal
- `shared/button.ts`: attribute component `button[appButton], a[appButton]`, so the native element keeps disabled, type, routerLink, href, download, popovertarget and the keyboard. Inputs: `variant` (`primary`, `secondary` default, `danger`, `danger-outline`, `ghost`), `size` (`sm` 2.25rem, `md` 2.75rem default, `lg` 3rem), `icon` (square, needs an `aria-label`). `aria-pressed="true"` or `aria-checked="true"` looks chosen. Pages tint it with `--btn-fg`, `--btn-bg`, `--btn-border`, `--btn-hover` (the bookcase does).
- `shared/back-link.ts`: the button with a drawn arrow and the words; `compact` shows only the arrow below 40rem.
- `shared/choice-group.ts`: one choice out of a few, a `<fieldset>` with real radio inputs drawn as pills (`boxed` for the segmented theme choice); arrow keys come from the browser.
- `shared/stepper.ts`: "label A− value A+" in a `<fieldset>`, value in an `<output>`.
- Cascade layers in `styles.css`: `@layer base, components;`. Shared component styles live in `components`, the global `a` color in `base`; page and component CSS outside a layer always wins, so a page can place or tint a shared control without specificity fights.

## Acceptance criteria
- No `.btn`, `.icon-btn`, `.tool` button look or `.back` button look left in page CSS or `styles.css`; every `<button>` and button-like `<a>` uses `appButton` (or a component built on it), except the rows listed in "Out of scope".
- Same height and look for the same kind of button on every page; keyboard focus visible; disabled looks disabled; reduced motion: no press animation.
- axe (WCAG 2.0 to 2.2 A and AA): no violations on the library, the settings page and the reader at 1920, 1366 (light and dark) and 390 px, menus open.
- The SonarQube warnings in the touched templates are fixed or explained.

## Tasks
- [x] T1. `button.ts`, `back-link.ts`, `choice-group.ts`, `stepper.ts` and `button.spec.ts`.
- [x] T2. Move every button: reader, settings page, bookcase, app bar, toast, job bar, confirm dialog, text size, theme choice; remove the old classes.
- [x] T3. Sonar: job bar output `cancel` renamed `cancelJob` (S7651); `role="status"` to `<output>`, popover menus `role="dialog"` to `<dialog popover>`, dock `role="region"` to `<section>`, `role="group"`/`role="radio"` to fieldsets and radio inputs (S6819). Kept on purpose: `tabindex="0"` on the reader text (a scrollable region must be reachable by keyboard, axe `scrollable-region-focusable`) and the click on a sentence without a key handler (making each sentence a tab stop would add hundreds of stops; the keyboard has the player and "Ouvir daqui" in the report).
- [x] T4. Checks: build, Vitest, Playwright and axe.
- [ ] T5. Owner review.
- [x] T6. (`shared/menu.ts`, `side-panel.ts`, `status-pill.ts`, `card.ts`.) Next shared pieces: popover menu window with its animation, side panel, status pill, panel card.

## Log
- 2026-12-22: T1 to T4 done (see the handoff task of this date). Vitest 59; `ng build` with no warnings; Playwright `.tmp/ux-check/ui.mjs` (library, theme menu, settings, reader, reader menu, keyboard choice, open player, audio menu) at 1920, 1366 light and dark, 390 px: axe no violations, no console errors; screenshots in `.tmp/ui-components/`. Also: the reader dock is 76rem wide (an open player and its buttons fit on one line), reader menus use `box-sizing: border-box` (the phone menu ran off the left edge), the shared text size is labeled "Tamanho do texto do site" (the reader menu showed two "Tamanho do texto" rows).
- 2026-12-23: T6 done on `feat/add-book`. `[appMenu]` (popover window, `from` top or bottom, `--menu-top`, `--menu-bottom`), `[appSidePanel]` (`heading`, close button, grows out of its button), `app-status` (`tone` ok, info, warn, muted), `[appCard]`. The Tema menu of the app bar now animates like the reader's. Removed from `styles.css`: `.panel`, `.badge`, `.status` and its colors. Checks: `ng build` with no warnings, Vitest 72, Playwright and axe at 1920, 1366 light and dark, 390 px and reduced motion: no violations, focus returns to the button.
