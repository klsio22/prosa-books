# 025: Usability and accessibility of the book page

Status: DONE (2026-12-22), the owner tries it (T6), on `develop` (owner, 2026-12-22: no feature branches, commit straight to `develop`).
Depends on: 022 (book page), 024 (storage layer)
Where to run: `web/` (book page, shared dialog), `api/` (delete routes), skill `.claude/skills/ux-accessibility/`

## Context (owner's review in the browser, 2026-12-22)
- Panel 05: the play button stays on the row while the player box below it is open, so pressing it again seems to do nothing. The owner expected play to open the player in place, like a drop down, and closing it to bring play back.
- Chapters are selected in panel 02, but "Gerar áudio" is in panel 05, far below. The owner did not find it ("cadê o botão para converter o capítulo?"); the button is disabled until a selected chapter has text, with no reason shown near the selection.
- Panel 03: the PDF page and the chapter text do not start at the same height (the text column has a label, the page column has none), and the text is small.
- There is no way to delete a chapter's audio (or text) to make it again; the owner wants a confirmation before deleting.
- The owner asked for a usability and accessibility skill to guide this and later screens.

## Goal
Every action sits where the user is looking when it is needed, never looks usable when it is not, and anything destructive asks first. The review panel is comfortable to read. WCAG 2.2 AA on the book page.

## Out of scope
"Marcar como revisado" (spec 026), voice saved per book (019 T2), new book upload (022 T3). A redesign of the look (022 D2).

## Owner decisions
- [x] D1 (owner, 2026-12-22). Player: play opens the player in place under that row; closing brings play back; one player at a time.
- [x] D2 (owner, 2026-12-22). Delete audio and text from the page, with a confirmation dialog.
- [x] D3 (agent, following the skill). "Apagar texto" moves the file to `text/backup/` (it can be restored by hand) instead of deleting it; "Apagar áudio" deletes the MP3 and rebuilds the whole book file from the chapters that are left (ffmpeg copy, seconds), or removes it when none is left. Both are refused while a narration job of the book is queued or running.

## Proposal
- Skill `ux-accessibility` (rules and checklist), listed in `AGENTS.md`.
- Panel 02: a toolbar right above the chapter table, shown with the selection count: "Extrair texto" and "Gerar áudio" (with the chosen voice and speed and a link to panel 04), each with the reason when it cannot run ("Nenhum dos marcados tem texto ainda: extraia primeiro"). Panel 05 lists the results and points to panel 02 to make more.
- Panel 05: each row has "Ouvir"; when it plays, the row opens the player under it and the button becomes "Fechar player". "Apagar áudio" on each row, with the dialog.
- Panel 03: both columns get a label line at the same height ("Página 37 (20 a 36)" and "Texto do capítulo"), the same height, and each scrolls by itself. Text size control (A-, A+, from 16 to 28 px, default 18 px) remembered in `localStorage`. "Apagar texto" with the dialog.
- Shared `ConfirmDialog` on the native `<dialog>` (focus on the safe button, Escape closes, focus returns).
- API: `DELETE /api/books/{slug}/chapters/{n}/audio` and `DELETE /api/books/{slug}/chapters/{n}/text` (write header, 404 when missing, 409 while a job of the book is active); the audio route also clears the saved position of that file.

## Acceptance criteria
- With chapter 3 marked, the toolbar above the table shows "Extrair texto" (or "Gerar áudio" once it has text) without scrolling; a disabled button shows its reason next to it.
- Pressing "Ouvir" on a row opens the player under that row and the button reads "Fechar player"; closing hides the player and brings "Ouvir" back.
- Deleting chapter 2's audio asks first; after it, chapter 2 has no audio, the whole book file has only the other chapters, and its saved position is gone. Cancel changes nothing.
- Panel 03: the page image and the text box start at the same line; A+ makes the text bigger and the size is kept after a reload.
- Keyboard only: every action above works with Tab, Enter, Space and Escape. No axe violations on the book page.
- pytest and Vitest cover the new routes, the dialog, the toolbar reasons and the player toggle.

## Tasks
- [x] T1. Skill `ux-accessibility` and `AGENTS.md`.
- [x] T2. API delete routes with tests (including path and job checks).
- [x] T3. `ConfirmDialog` and the selection toolbar in panel 02.
- [x] T4. Player in place and delete audio in panel 05.
- [x] T5. Panel 03 alignment, text size, delete text.
- [ ] T6. Check with the keyboard, at 390 px and with axe; owner tries it. Done by the agent: axe (WCAG 2.0 to 2.2 A and AA) shows no violations, 390 px has no horizontal scroll, screenshots in `.tmp/ux-check/`. Missing: the owner tries it.

## Log
- 2026-12-22: spec written from the owner's review in the browser.
- 2026-12-22: built. API: `api/audiobooks/deleting.py` (`DELETE .../chapters/{n}/audio` rebuilds the whole book file through the new `joining.py`, shared with the worker, and clears the positions of the chapter and the whole book file; `DELETE .../chapters/{n}/text` moves the file to `text/backup/<name>-deleted-<time>.txt`; 404 when missing or a symlink out, 409 while a job of the book is active, 403 without the write header). Web: selection bar above the chapter table (extract and generate with the reason when they cannot run, voice and speed with a link to panel 04), panel 05 with "Ouvir" that opens the player inside its row and turns into "Fechar player", "Apagar áudio" and "Apagar texto" through `shared/confirm-dialog.ts` (native `<dialog>`), panel 03 with a label on each column at the same height, the same height for page and text, and a text size control (16 to 28 px, default 18, kept in `localStorage`). The disabled "Marcar como revisado" button was removed until spec 026 builds it. Buttons center their content; small buttons are at least 32 px high; status pills 14 px. pytest 139 and Vitest 39 passed; axe: no violations (one found and fixed: the A- and A+ names did not contain the visible text).
