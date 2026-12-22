# 027: Reader style interface redesign

Status: IN PROGRESS (2026-12-22) on branch `feat/reader-interface` (from `develop`, checked out in the main folder so the owner can work on it too), PR into `develop`. Owner (2026-12-22): separate branch and pull request, not direct commits.
Depends on: 022 (book page), 025 (usability rules, skill `ux-accessibility`), 026 (review state)
Where to run: `web/`

## Context (owner, 2026-12-22)
- After specs 025 and 026 the owner still finds the accessibility of the page poor. The current look was inspired by Vellichor (spec 022 D2); in use, the owner does not like it.
- Reference: the Apple Books reader (the "Livros" app on the Mac). The owner shared a screenshot of a book open in it. What it shows:
  - a thin top bar: back arrow on the left, the book title centered, and on the right "Aa" (font and size), a list icon (table of contents), full screen and a "more" menu;
  - the text in book columns on white, large serif type, generous margins, nothing else on the page;
  - the table of contents ("Sumário") as a panel that slides over the right side, with a search box and each chapter with its page number; close with an X;
  - a quiet progress line at the bottom ("12-15 de 598 (2%)").
- Keep the current colors and the light/dark/system theme (the owner likes them).
- Owner's idea (2026-12-22), the core of this spec: **the book in the middle of the screen, like a real book**, with pages that turn (page flip, as some sites do). The generate options stay, as tools around it. **Read along:** when a chapter's audio plays, the book shows the passage being read, marks it as it goes (what was read, what is being read, the path so far), and **turns the page by itself** when the reading reaches the end of the page.
- What read along needs (agent, checked against the code on 2026-12-22): the time where each sentence starts in the audio. Kokoro narrates in segments (`scripts/texto_para_mp3_kokoro.py` already reports paragraph progress), so new chapters can write a timing file while they are narrated, at no extra cost. Chapters made before (1 and 2) need either a new narration or an alignment of the existing audio with the text (Whisper, spec 020), without narrating again. Word by word timing is possible with Whisper word timestamps but less reliable in Portuguese; sentence level first.
- Owner's layout (2026-12-22, after looking at the Open Library BookReader):
  - **Desktop:** the book takes the middle of the screen, like the Open Library / Internet Archive BookReader (two pages that turn). It replaces today's review area (PDF page beside the text).
  - **Chapters:** a floating button opens the chapter list as a side panel, like the "Sumário" of Apple Books (today's panel 02).
  - **Book information** (today's panel 01 "Fonte": author, pages, words, counts, estimates) goes into a menu, not a panel on the page.
  - **Voice:** a drop down below the book (today's panel 04).
  - **Audio output** (today's panel 05): while a chapter plays, a bar stays at the bottom, floating like today's narration job bar with its percentage.
  - **Top bar:** to be improved (title, menus).
  - **Mobile:** simpler. One menu with every option and the book information (title, words...). Instead of the two page book, one page of text that scrolls vertically, like an e-book reading app; the extracted text as it is today already reads well. The PDF page view, if shown, is vertical too.
- This brings back the idea of spec 020 T1 (sentence `.vtt`, dropped as subtitles on 2026-12-22) as the timing file of read along, not as subtitles.

- Owner (2026-12-22): this branch is where every screen change asked so far comes together (the ideas of specs 025 and 027 and any later one that touches the interface), to make the app nicer to look at and accessible, following the skill `ux-accessibility`.

## Goal
A book on the screen that turns its pages and follows the audio (read along), in a calmer, reader style interface where the text is the main thing and the tools (chapters, font, voice, audio) open as menus and panels on demand, with WCAG 2.2 AA (skill `ux-accessibility`).

## Out of scope
New features (they come from their own specs); changing colors.

## Owner decisions
- [x] D1. Layout (owner, 2026-12-22): the book in the middle (desktop, two pages that turn) or one vertical page (mobile), with a top bar, instead of the long page of numbered panels; library and job bar kept.
- [x] D2. Chapter list (owner, 2026-12-22): side panel opened by a floating button, like the Apple Books "Sumário" (search, part headings, status pill and actions per chapter).
- [x] D3. Menus (owner, 2026-12-22): book information in a menu; "Aa" menu for font family, size, line spacing and theme (agent's proposal inside it), remembered on this computer.
- [x] D4. Audio (owner, 2026-12-22): a bar fixed at the bottom while a chapter plays, like the job bar (progress shown); voice as a drop down below the book.
- [ ] D5. Static mockup first (like spec 022 T1) for the owner to approve before wiring. Recommendation: yes.
- [x] D6. Book view with page turns: a page flip library or own CSS. **Answered (owner, 2026-12-22): our own page curl, like StPageFlip's corner fold (option B), no new dependency.** Checked on npm and OSV.dev: `page-flip` (StPageFlip, MIT) last released in 2021; `@gullabs/flipbook-core` is a maintained fork but MPL-2.0 and four months old; `@labsforge/flipbook` (Angular) has no license; turn.js needs jQuery. Every library wants one element per page, which would break the column pagination and read along. Keep `prefers-reduced-motion` (turn without animation), keyboard (arrows) and screen reader access.
- [x] D7. Read along granularity: sentence first (built 2026-12-22, recommendation); word later if the owner wants it.
- [ ] D8. Timing for chapters already narrated: align with Whisper (no new narration, recommended) or narrate again.

## Proposal
- New reader page, built next to the current book page first (route `/ler/:slug`) so nothing breaks while it grows; it replaces `/livro/:slug` when the owner approves it.
- Desktop: top bar (back, title, book information menu, "Aa" menu), the book in the middle (two pages of the chapter text; page turns with buttons, arrow keys and, after D6, a page flip animation), a floating "Capítulos" button with the side panel, the voice drop down below the book, the audio bar at the bottom.
- Mobile (below 48 rem): one column, text scrolling vertically, one menu with every option and the book information.
- Later in this branch: read along (D7, D8, T1b), extract and generate actions inside the chapter panel, review mode (PDF page beside the text) as a toggle.
- References: [Open Library BookReader](https://openlibrary.org/dev/docs/bookreader) (AGPL-3.0: reference only, no code copied), [StPageFlip](https://github.com/Nodlik/StPageFlip) (page flip, MIT per npm listings, confirm the LICENSE file), [EPUB 3 Media Overlays](https://www.w3.org/publishing/epub32/epub-mediaoverlays.html) (standard for text synchronized with audio, used by Apple Books "Read Aloud" and Thorium Reader), [Calliope](https://arxiv.org/html/2602.10735) (2026 paper: offline TTS that writes the timing while narrating, same idea as T1b).

## Tasks
- [ ] T1. Owner answers D5 to D8 (D1 to D4 answered on 2026-12-22).
- [ ] T1b. Timing file per chapter (`audio/chapters/chapterNN.timing.json`: sentence, start, end), written by the narration; alignment job for older chapters (with spec 020).
- [ ] T2. First structure in the branch (real data, not a static mockup); owner review. Done by the agent on 2026-12-22: route `/ler/:slug` (`web/src/app/features/reader/`), see the log; missing: the owner's review.
- [x] T2b. Page curl (D6): `web/src/app/features/reader/page-curl.ts` (geometry, tested) and the turn layers in the reader.
- [ ] T3. Build, tests, axe, keyboard and 390 px checks; PR into `develop`.

## Log
- 2026-12-22: spec written from the owner's request and the Apple Books screenshot (not stored in the repository: it shows text of a copyrighted book).
- 2026-12-22: owner's idea added: the book in the middle of the screen with page turns, read along that marks the passage being spoken and turns the page by itself; timing file needed (D6 to D8, T1b).
- 2026-12-22: owner's layout recorded (book in the middle like the Open Library BookReader, floating chapter button, book information and "Aa" menus, voice drop down, audio bar at the bottom, simpler mobile with vertical text); D1 to D4 answered; references added. Branch `feat/reader-interface` created from `develop`; release PR #22 (`develop` into `main`) opened first.
- 2026-12-22: first structure built on `feat/reader-interface`: route `/ler/:slug` next to the old page (the global header hides there). Top bar (back, title and chapter, "Livro" information menu, "Aa" menu with size 16 to 32 px, serif or sans, spacing and theme, kept in `localStorage`; on a phone one "Menu" with all of it plus the voice). The chapter as a book: two columns of light paper with a spine line, turned with the side buttons or the arrow keys (columns scrolled by exactly one spread; smooth unless reduced motion), "Páginas 3 e 4 de 26". Floating "Capítulos" button opens a side panel (popover) with search, parts, "com áudio" / "com texto" and the first page. Chapter without text: "Extrair o texto deste capítulo" in place of the book. Bottom bar: voice drop down and "Ouvir este capítulo" (player with resume) or "Gerar o áudio deste capítulo"; the narration job bar floats above it. Phone: one column scrolling vertically. Checks: Vitest 44 (3 new), axe no violations, no horizontal scroll at 390 px; screenshots `.tmp/ux-check/reader-*.png`, seen through `ng serve --port 4300` (proxy to the running app, so the chapter 3 narration was not interrupted).
- 2026-12-22: read along built: the reader loads `chapterNN.timing.json` (written by the Whisper check, spec 020) and shows the chapter sentence by sentence; while the audio plays, the sentence being read is highlighted, the ones already read get a thin marker line (the path so far), and the page turns by itself (on a phone the text scrolls) when the reading leaves the page; "Acompanhar a leitura" switches it off; clicking a sentence plays from it. Without timing the bar says to check the chapter first. Component style budget raised to 10 kB (warning) and 16 kB (error): the reader is the main page. Vitest 46.
- 2026-12-22: top bar of the app redone (owner: "o reader" meant this header): slim sticky bar with the app icon and name, the server state (dot; words only when something is wrong, always read by screen readers), "Biblioteca" and a "Tema" menu (popover with Sistema, Claro, Escuro); the thick black line and the tagline left the bar (the tagline is under the library title, now the page `h1`). On a phone the theme button keeps only its icon. Checks with Playwright and `@axe-core/playwright` (owner's request: Playwright for every screen and accessibility check): no WCAG A/AA violations on the library and book pages, light and dark; keyboard order brand, Biblioteca, Tema, content; no horizontal scroll at 390 px.
- 2026-12-22: reader page redone after the owner found it strange (checked with Playwright and axe at 1920, 1366 and 390 px, light and dark: no violations): the page is now a reading app in three rows (top bar, the book, a dock), so nothing covers the book; the paper has a soft shadow and a shaded spine instead of the black border and hard shadow; quiet arrows to turn; page color in the "Aa" menu (automatic, light, sepia, dark; automatic follows the theme, so the dark theme gets a dark page; read along marks use the colors of each page); the dock keeps the play button, the check report and an "Áudio" menu with the voice and the Whisper model and button; the narration or check progress sits inside the dock; on a phone the floating "Capítulos" button sits above the dock on the right.
- 2026-12-22: page curl built (D6, owner chose our own, option B). The book jumps to the target spread at once and two copies of the text are drawn over it while the page turns: the spread being left (clipped to the flat part) and the target page on the back of the leaf (moved over the fold with one CSS matrix), plus a shade on the back and one on the uncovered page. The fold line is the perpendicular bisector of the lifted corner and the pointer, clamped so the page cannot stretch past the spine. The arrows, the keys and read along turn with an automatic curl (650 ms, from the bottom corner, a little arc); a mouse or finger can lift an outer corner (top or bottom): released past the spine it turns, before it lays back, a tap turns it. Reduced motion keeps the instant turn and no drag. The copies are `aria-hidden` and `inert`, not focusable. Phone (one scrolling column) has no turns. Checks: Vitest 53 (7 new for the geometry), Playwright: next, back with ArrowLeft, a short drag lays back, a long drag turns, reduced motion is instant, no console errors; axe no violations at 1920, 1366 and 390 px; screenshots `.tmp/page-flip/` (light, sepia, dark).
- 2026-12-22: page turn no longer scrolls the page: the lifted leaf may reach past the paper, so the book area (`.stage`) clips it on wide screens (`overflow: clip`, no scroll container); phones unchanged. Playwright measured the document size during turns and corner drags out of the paper (always the viewport size at 1920 and 1366); axe no violations at 1920, 1366 and 390 px.
