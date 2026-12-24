# 029: Queue of chapters to convert to audio

Status: PLANNED (2026-12-23). The owner explained the idea (D1, D2, D5, D6); not started.
Depends on: 016 (job queue and worker), 027 (reader), 028 (shared components)
Where to run: `api/audiobooks/`, `web/src/app/features/reader/`, `web/src/app/shared/`

## Context
- Owner request (2026-12-23): chapters to convert should wait in a queue.
- Today the reader sends one chapter at a time ("Gerar o áudio deste capítulo"). While a book has a job queued or running, the button is disabled ("Espere a narração atual terminar") and `POST /api/jobs` answers 409 "This book already has a job in progress." (`api/audiobooks/jobs.py`).
- What already exists: the `jobs` table, a worker that runs one job at a time in order of arrival (`claim` in `worker.py`), live progress (SSE), cancel, and jobs going back to the queue after an interruption. `POST /api/jobs` already accepts up to 200 chapters in one job, and two different books can already wait in line.
- So a whole book means coming back to the page for every chapter: 88 entries in a private book.
- Measured on the owner's computer (table `jobs`, voice `pm_santa`, speed 1): chapter 2, 24 min 00 s of work for 22 min 04 s of audio; chapter 3, 14 min 55 s for 27 min 43 s; chapter 4, 16 min 55 s for 29 min 30 s. Chapters 3 and 4 together: about 1.8 s of audio per second of work, about 318 words per minute of work. At that pace a private book (167,684 words) takes about 9 h, so it runs overnight.
- What a restart does today: the job goes back to the queue (at once when the worker stops cleanly, after 3 minutes without a heartbeat when the computer is cut off). Finished chapters are skipped. The chapter that was being made starts again from its first paragraph, because `narrate_kokoro.py` keeps the whole chapter in memory and writes it only at the end. No broken MP3 is left in its place: it is written to `chapterNN.parcial.mp3` and renamed when complete.

## Goal
Put one, several or all chapters in the queue at any moment, also while another one is converting, see the percentage of the current one and what is waiting, cancel or take chapters out, and go on after a restart without losing the work done.

## Out of scope
Converting two chapters at the same time (one already uses the processor), scheduling by hour, turning the computer off at the end, NVIDIA (016 T4).

## Owner decisions
- [x] D1. One chapter at a time: the next starts only when the one before ends (owner, 2026-12-23). So one job per chapter, each ready to hear as soon as it ends.
- [x] D2. Order of arrival, whatever the chapter number: 1 converting, then 3 asked for, gives 1 and 3 (owner, 2026-12-23). A button to pass a chapter to the front is not in this spec.
- [ ] D3. Where to choose many chapters: checkboxes in the "Capítulos" window of the reader, plus "Converter todos os que faltam". Recommendation: yes. Not answered yet.
- [ ] D4. When a chapter fails, go on with the next ones and show the failed one with "Tentar de novo". Recommendation: yes. Not answered yet.
- [x] D5. Show the percentage of the current chapter, as today, and next to it an estimate of the time left (the owner first left the estimate out, then asked for it the same day, if it fits the page well). Cancel the current one, take one out, or empty the queue (owner, 2026-12-23).
- [x] D6. After the computer or the server restarts, go on from where it stopped, if possible (owner, 2026-12-23). It is possible: see "Going on after a restart".

## Proposal
- API: the limit of one active job per book goes away; a chapter that is already queued or running is not queued twice (409 for one chapter, skipped and reported when many are sent). The check and the insert happen in one transaction, so two tabs cannot queue the same chapter. A limit on waiting jobs (999, the most chapters a book can have).
- Voice and speed are saved with each queued chapter, as today: changing the voice later does not change what is already waiting. The page says so.
- Actions that depend on "no job in progress" are checked again: delete the audio, the text or the book (refused while it has a chapter queued or running, with an "empty the queue" way out), and the timing for read along (it waits in the same queue).
- The full book MP3 is joined after the last waiting chapter of the book, not after each one.
- Page: the bar of the current job shows "Convertendo: capítulo X" and "N na fila", and opens a panel (`appSidePanel`) with the waiting chapters in order, "Cancelar" for the current one, "Tirar da fila" and "Esvaziar a fila" (asks first). Each chapter in the "Capítulos" window shows `na fila` or `convertendo` (`app-status`).

### Time left on the page
- Bar of the current chapter: `Capítulo 3 · 45% · faltam cerca de 8 min`. The percentage comes first; on a phone the time goes to a second line.
- Queue panel: `cerca de 15 min` beside each waiting chapter, and the total at the top: `3 na fila · cerca de 45 min`.
- Always "cerca de", in whole minutes (`menos de 1 min` at the end; hours above 60 min). In the first minute of a chapter: `calculando o tempo...`, never a number that jumps. A screen reader is not told of every change.
- How it is worked out: words left divided by the words per minute of this run; for the waiting chapters, the average of the last finished narrations on this computer. With none yet, a fixed number (about 300 words per minute). Time stopped by a restart does not count.

### Going on after a restart
- The narration saves the audio of each paragraph as it is made, in a work folder on the disk, outside the container's temporary folder (which is lost in a restart). Each piece is written under a temporary name and renamed when complete, so a power cut never leaves half a piece in use; a piece that does not open is made again.
- When the chapter comes back, the finished pieces are reused and the narration goes on from the next paragraph. At most the paragraph being made is lost.
- The pieces are used only when the text, the voice, the speed and the pause are the same (a hash kept beside them). If the text was edited meanwhile, the chapter starts again.
- The MP3 is made at the end from all the pieces, as today, and must sound the same as one made without a stop. The pieces are deleted when the chapter is done, cancelled or its book is deleted. Space: about 80 MB for a chapter of 28 minutes.

## Acceptance criteria
- With chapter 5 converting, chapters 6 and 7 can be queued and are converted in order with nobody on the page.
- The same chapter sent twice (two tabs) is in the queue once.
- Taking a waiting chapter out does not stop the current one; emptying the queue asks first.
- A chapter that fails does not stop the next ones.
- The current chapter shows its percentage and the time left; the next one starts by itself when it ends.
- Halfway through a chapter, the time left is within 25% of the real one when the computer is not busy with something else.
- With the worker stopped by force in the middle of a chapter, the queue goes on in the same order, the chapter goes on from the paragraph where it was, and the MP3 has the same length as one made without a stop.
- Text edited between the stop and the return: the chapter is made again from the start.
- Keyboard, 390 px and axe (WCAG 2.2 AA): no violations.

## Tasks
- [ ] T1. Owner answers D3 and D4 (D1, D2, D5, D6 answered).
- [ ] T2. API and worker: many jobs per book, no repeated chapter, take out, empty; tests (order, repeated chapter, failure, restart, delete while queued).
- [ ] T3. Full book joined once, at the end of the book's queue.
- [ ] T4. Reader: choose chapters, "Converter todos os que faltam", queue panel, status per chapter.
- [ ] T5. Go on from the paragraph where it stopped (`narrate_kokoro.py` and the worker), with a test that kills the worker in the middle.
- [ ] T6. Checks (pytest, Vitest, Playwright and axe on an isolated library); owner tries it.
- [ ] T7. Time left in the bar and in the queue panel, with a screenshot for the owner to approve the look.

## Risks
- A long queue made with the wrong spoken title or voice wastes hours. In a private book the chapters are titled only "1", "2": the narrator says "1." and not "Capítulo um.". Fix that before queueing the whole book.
- The computer going to sleep stops the work; the queue goes on when it wakes up, but the night is lost. The page should say that the computer must stay on.

## Log
- 2026-12-23: spec created from the owner's request, with the times of the jobs already run.
- 2026-12-23: the owner explained the order (one by one, order of arrival), asked for the percentage, for a time estimate if it fits the page, for a way to cancel, and to go on after a restart if possible. Checked in the code: the queue already survives a restart; going on in the middle of a chapter is new work (T5).
