---
name: ux-accessibility
description: >
  Usability and accessibility rules for this project's web page (spec 025): WCAG 2.2
  level AA, clear actions next to what they act on, buttons that never look usable when
  they are not, confirmation before destructive actions, readable text sizes, keyboard and
  screen reader support. Use whenever designing, changing or reviewing a screen, panel,
  button, dialog, player, form or style in web/, and when the owner says "usabilidade",
  "acessibilidade", "UX", "botão", "confuso", "não achei", "fonte pequena", "alinhamento",
  "a11y".
---

# Usability and accessibility (this project)

Talk to the owner in Brazilian Portuguese; code, comments and docs in English (`AGENTS.md`). Apply together with `angular-best-practices` (Angular rules) and `owasp-security`.

The owner is the user. Their complaints are the test cases: if they had to ask "where is the button?" or "why does nothing happen?", the screen is wrong, not the user.

## 1. Actions
- **Next to what they act on.** An action that uses a selection sits right by the selection (same panel, same toolbar), not in another panel further down. If an action is repeated elsewhere, both places must behave the same.
- **One obvious next step.** For a row (a chapter), show the action that fits its state: no text -> "Extrair texto"; text and no audio -> "Gerar áudio"; audio -> "Ouvir", "Baixar", "Apagar". Batch actions for the selection go in one toolbar that appears with the selection and says how many items it acts on ("Gerar áudio de 2 capítulos").
- **Never a dead button.** A control the user cannot use now is either hidden (when it makes no sense in this state) or disabled *with the reason shown next to it* ("Marque um capítulo com texto"). Do not leave a clickable-looking button that does nothing.
- **A control replaces itself when it opens something.** A play button that opens the player becomes the player (or a "Fechar" control) in the same place; closing brings the play button back. Only one player plays at a time.
- **Destructive actions ask first.** Deleting text or audio opens a confirmation dialog that names exactly what is deleted and what it costs ("O áudio do capítulo 3 será apagado. Para tê-lo de novo é preciso gerar outra vez, cerca de 20 minutos."). The safe button has the focus; the destructive one is red and says the verb ("Apagar áudio"), never "OK". Use the native `<dialog>` with `showModal()`, `aria-labelledby`, Escape closes, focus returns to the button that opened it.
- **Feedback.** Long work shows progress in place (and in the job bar). Toasts only for results, warnings and errors, never for information (owner rule). Errors say what happened and what to do.

## 2. Reading and layout
- Body text at least 16 px (`1rem`), long reading text (review panel) 18 px or more, line height 1.5 or more, line length about 60 to 80 characters. Sizes in `rem` so the browser zoom and the user's font size work.
- The review panel offers a text size control (A-, A+) that is remembered (`localStorage`), and the page image zooms with it.
- Side by side panels start at the same top line; labels sit above both columns at the same height; each column scrolls on its own with the same height.
- Works at 320 px wide and at 200% zoom without horizontal scrolling (WCAG 1.4.10).

## 3. WCAG 2.2 AA checklist (most relevant here)
- Contrast: text 4.5:1, large text and UI parts (borders of inputs, icons, focus ring) 3:1, in light and dark themes (1.4.3, 1.4.11).
- Keyboard: everything works with Tab, Shift+Tab, Enter, Space, Escape; visible focus ring on every control; focus is never hidden behind sticky bars (2.1.1, 2.4.7, 2.4.11).
- Target size at least 24 x 24 CSS px, better 44 x 44 for main actions (2.5.8).
- Names: every button and input has an accessible name; icon-only buttons have `aria-label`; checkboxes in tables are labelled by their row (4.1.2, 2.5.3: the visible label is part of the name).
- Status messages (progress, "salvo", errors) are announced with `role="status"` or `aria-live` without moving focus (4.1.3).
- Do not rely on color alone for state (status pills have text) (1.4.1).
- Respect `prefers-reduced-motion` and `prefers-color-scheme`.
- Headings in order, one `h1` per page, landmarks (`header`, `nav`, `main`).

## 4. How to check a change
1. Walk the owner's task with the keyboard only (for example: pick chapter 3, extract, generate, listen, delete the audio).
2. Check every button: is it where the eye is when it is needed? Does it say why it cannot be used?
3. Zoom to 200% and narrow to 390 px.
4. Run axe with **Playwright** (`@axe-core/playwright`, tags `wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa`, `wcag22aa`) on every changed page, in light and dark themes, and fix every issue; record the result in the spec log. The owner asked for Playwright for all screen and accessibility checks (2026-12-22).
5. Screenshots with Playwright (wait for a selector, not for "network idle": the page keeps an event stream open) in `.tmp/<topic>/` for the owner. Keyboard walks too: `page.keyboard.press('Tab')` and check where the focus is.
