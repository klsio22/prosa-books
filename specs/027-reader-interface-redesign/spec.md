# 027: Reader style interface redesign

Status: DRAFT (2026-12-22), waiting for the owner's plan review. Owner (2026-12-22): this one is a separate branch and pull request into `develop` (more work than the direct commits of specs 024 to 026), after the backlog items already started.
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
- This brings back the idea of spec 020 T1 (sentence `.vtt`, dropped as subtitles on 2026-12-22) as the timing file of read along, not as subtitles.

## Goal
A book on the screen that turns its pages and follows the audio (read along), in a calmer, reader style interface where the text is the main thing and the tools (chapters, font, voice, audio) open as menus and panels on demand, with WCAG 2.2 AA (skill `ux-accessibility`).

## Out of scope
New features (they come from their own specs); changing colors.

## Owner decisions
- [ ] D1. Layout: one reading view per chapter (page image and text, or text only) with a top bar, instead of the long page of numbered panels. Recommendation: yes, with the library and the job bar kept.
- [ ] D2. Chapter list as a side panel ("Capítulos", with search, part headings, status pill and actions per chapter), opened from the top bar. Recommendation: yes.
- [ ] D3. "Aa" menu for font family (serif or sans), size, line spacing and theme. Recommendation: yes, remembered on this computer.
- [ ] D4. Audio: a player bar fixed at the bottom (play, chapter, time, speed), opened when audio exists. Recommendation: yes.
- [ ] D5. Static mockup first (like spec 022 T1) for the owner to approve before wiring. Recommendation: yes.
- [ ] D6. Book view with page turns: a page flip library or own CSS. Recommendation: check the latest MIT licensed page flip libraries (skill `dependency-versions-and-cves`) against own CSS 3D transforms; respect `prefers-reduced-motion` (turn without animation) and keep keyboard (arrows) and screen reader access.
- [ ] D7. Read along granularity: sentence (recommended first) or word.
- [ ] D8. Timing for chapters already narrated: align with Whisper (no new narration, recommended) or narrate again.

## Proposal
To be written with the owner after D1 to D5. Start from the skill `ux-accessibility` and the Apple Books reference above; keep the API as it is.

## Tasks
- [ ] T1. Owner answers D1 to D8.
- [ ] T1b. Timing file per chapter (`audio/chapters/chapterNN.timing.json`: sentence, start, end), written by the narration; alignment job for older chapters (with spec 020).
- [ ] T2. Static mockup in a branch; owner review.
- [ ] T3. Build, tests, axe, keyboard and 390 px checks; PR into `develop`.

## Log
- 2026-12-22: spec written from the owner's request and the Apple Books screenshot (not stored in the repository: it shows text of a copyrighted book).
- 2026-12-22: owner's idea added: the book in the middle of the screen with page turns, read along that marks the passage being spoken and turns the page by itself; timing file needed (D6 to D8, T1b).
