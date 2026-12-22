# 023: Resume audio where it stopped

Status: DONE (2026-12-22), on branch `feat/playback-position`; the owner tries it in the browser (T5). D1 to D3 follow the recommendations: assumed when the owner asked to build every pending feature at once; the owner can still change them.
Depends on: 016 (database access: SQLAlchemy, Alembic, sessions; this can be the first table), 022 (player in panel 05)
Where to run: `api/` (table, migration, routes) and `web/` (player)

## Context
- Owner request (2026-12-22): after a page reload, the player should come back where the listener stopped. The owner suggested saving the minute in the database, with `localStorage` as a quick copy.
- Today the player is a plain `<audio controls>` in panel 05 (spec 022). Audio files are served read only with Range requests (`GET /api/books/{slug}/audio/{file}`), so seeking to any second already works.
- The database exists (PostgreSQL 18 in Compose) but the app has no tables, models or migrations yet (spec 016 T3).
- One listener, one computer, no accounts (spec 016 out of scope).

## Goal
Reloading the page, closing the tab or opening the book later shows the last played file with the player at the saved second, paused, ready to continue.

## Out of scope
Several listeners or devices with conflict resolution, play statistics, bookmarks with notes, autoplay after reload (browsers block it).

## Owner decisions
- [x] D1 (assumed, recommendation). Where the position lives. Recommendation: the database is the source of truth; `localStorage` keeps a copy so the page restores at once and still works if the API is down for a moment. On load the newer of the two wins (by `updated_at`).
- [x] D2 (assumed, recommendation). One position per file or only the last one per book? Recommendation: one row per audio file (each chapter keeps its own position), plus "last played file" per book derived from the newest row.
- [x] D3 (assumed, recommendation). When to save. Recommendation: every 10 s while playing, on pause, on seek, and when the page is hidden (`visibilitychange`, sent with `fetch(..., {keepalive: true})`); a finished file (within 5 s of the end) clears its position so it starts over next time.

## Proposal
- Table `playback_positions`: `book_slug` (text, slug pattern), `file_name` (text, audio file pattern), `position_seconds` (numeric, `>= 0`), `duration_seconds` (numeric, nullable), `updated_at` (timestamptz). Primary key (`book_slug`, `file_name`). First Alembic migration of the project.
- API:
  - `GET /api/books/{slug}/positions`: every saved position of the book, newest first.
  - `PUT /api/books/{slug}/positions/{file}` with `{ "positionSeconds": 123.4, "durationSeconds": 1362.1 }`: upsert. Validated with Pydantic (`extra="forbid"`, `0 <= position <= duration + 5`), slug and file name by the same patterns as the audio routes, and the file must exist in the book's audio folders.
  - `DELETE /api/books/{slug}/positions/{file}`: clear (used when a file ends).
  - Changing requests need the header token planned in spec 016 (security).
- Web: a `PlaybackService` wraps the `<audio>` element: restores the position (local copy first, then the API), throttles saves, handles `pause`, `seeked`, `ended`, `visibilitychange`. Panel 05 opens the last played file on load, paused, with a "Continuar de 12 min 30 s" label.

## Acceptance criteria
- Play chapter 1 to 12:30, reload: the player shows chapter 1 at 12:30, paused; play continues from there.
- Same after closing the browser and reopening the page.
- With the API stopped, the reload still restores from `localStorage`; the position reaches the database once the API is back.
- Playing to the end clears the position.
- Invalid slug, file or values are refused (400/404/422) and nothing outside the books folder is touched.

## Tasks
- [x] T1. Owner answers D1 to D3 (assumed by the recommendations, 2026-12-22).
- [x] T2. Database setup if spec 016 T3 has not done it yet: SQLAlchemy 2 models, Alembic, session dependency, tests against a throwaway PostgreSQL.
- [x] T3. Table, migration and the three routes, with pytest (including security cases).
- [x] T4. `PlaybackService` and panel 05 changes, with Vitest.
- [ ] T5. Owner tries it in the browser.

## Log
- 2026-12-22: spec created from the owner's request (resume after reload, saved in the database with a local copy).
- 2026-12-22: built (branch `feat/playback-position`, stacked on `feat/narration-jobs`). Migration `0002_playback_positions` (primary key book and file, position not negative). Routes `GET /api/books/{slug}/positions`, `PUT` and `DELETE /api/books/{slug}/positions/{file}` (protection header, file must exist in the book's audio folders, a position within 5 s of the end clears the row). Web: `PlaybackService` (local copy plus API, the newer wins, `fetch` with `keepalive` when the page hides) and the `appResume` directive on the `<audio>` (seek on load, save every 2 s locally and 10 s to the API, on pause, seek and hide; clear at the end). On load the page brings back the last played file, paused, with "continuar de 12 min 30 s". 92 pytest and 37 Vitest tests pass.
