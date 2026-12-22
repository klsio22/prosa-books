# 026: Mark a chapter text as reviewed

Status: DONE (2026-12-22), on `develop`; the owner tries it (T3).
Depends on: 022 (review panel), 023 (database), 025 (selection bar, status pills)
Where to run: `api/` (table, migration, routes, chapter list), `web/` (review panel, chapter table)

## Context
- The review panel (spec 022, panel 03) shows the PDF page beside the chapter text and saves edits, but there is no way to say "this chapter is checked". The button was a placeholder and spec 025 removed it (no dead buttons).
- The owner reviews chapter by chapter (spelling of names, commas, words the extraction dropped, spec 007) before narrating.
- Texts live in files (`books/<slug>/text/chapterNN.txt`, spec 024); state of the app lives in PostgreSQL (spec 016).

## Goal
The owner marks a chapter as reviewed from panel 03 and sees, in the chapter table and the book facts, which chapters are reviewed. If the text changes after the review (an edit, a new extraction), the chapter shows "changed after review" instead of silently staying "reviewed".

## Out of scope
Review notes or comments, several reviewers, blocking narration of unreviewed chapters (the owner decides; the table shows the state).

## Owner decisions
- [x] D1 (agent, owner to confirm by using it). A review is tied to the exact text: the database keeps the SHA-256 of the text at the moment of the review. Same text: "revisado"; different text: "alterado após a revisão"; no text: no review shown.
- [x] D2 (agent). Saving an edit does not clear the review by itself; the hash comparison shows "alterado após a revisão" and the owner marks it again.

## Proposal
- Table `chapter_reviews`: `book_slug`, `chapter` (primary key together), `text_sha256` (64 hex), `reviewed_at`. Alembic `0004_chapter_reviews`.
- `PUT /api/books/{slug}/chapters/{n}/review`: marks the current text (404 when the chapter has no text); `DELETE` removes the mark. Write header required.
- Chapter list: `review: "none" | "reviewed" | "changed"`; book summary: `chaptersReviewed`. Without a database the chapter list still works and shows `none`.
- Web: panel 03 "Marcar como revisado" (or "Desmarcar revisão"), disabled with the reason "Salve as alterações antes" while the text has unsaved edits; status pill in the chapter table ("revisado", "alterado após a revisão", "com texto", "sem texto"); "revisados" in panel 01.

## Acceptance criteria
- Marking chapter 1 shows "revisado" in the table and in panel 03; a reload keeps it.
- Editing and saving chapter 1 turns it into "alterado após a revisão"; marking again brings back "revisado".
- Deleting the text (spec 025) hides the review; unmarking removes it.
- Invalid chapter, missing text, missing header: 404, 404, 403. Without a database: the chapter list works, the mark route answers 503.
- pytest and Vitest cover the above.

## Tasks
- [x] T1. Table, migration and routes, review state in the chapter list, with tests.
- [x] T2. Panel 03 button, table pill, panel 01 count, with tests.
- [ ] T3. Check on the real app; owner tries it.

## Log
- 2026-12-22: built. `api/audiobooks/reviews.py` (`PUT` and `DELETE /api/books/{slug}/chapters/{n}/review`), table `chapter_reviews` (migration `0004_chapter_reviews`, checks on chapter range and hash format), review state in `books.py` (`review` per chapter, `chaptersReviewed` per book; the hash is cached by file time and size; without a database the list still works with `none`). Web: status pill per chapter (sem texto, com texto, revisado, alterado após a revisão), "revisados" in panel 01, "Marcar como revisado" / "Marcar como revisado de novo" / "Desmarcar revisão" in panel 03, disabled with the reason while there are unsaved edits. pytest 147 and Vitest 40 passed; on the real app chapter 1 was marked, checked in the table and panel 03 (screenshots in `.tmp/ux-check/`), then unmarked so no review stays that the owner did not make.
- 2026-12-22: spec written (owner's backlog item "Marcar como revisado", state in the database).
