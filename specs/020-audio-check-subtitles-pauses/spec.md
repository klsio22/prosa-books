# 020: Audio check, sentence subtitles and pause marks

Status: IN PROGRESS (2026-12-22) on branch `feat/reader-interface` (owner: build it with the reader interface, spec 027). Sentence timing built; the audio check report was dropped by the owner (D3); pause marks (T2) later.
Depends on: 016 (worker jobs), 019 (voice settings)
Where to run: project root, in `scripts/`

## Context
- A full book is 15 to 20 hours of audio. Nobody listens to all of it to find reading errors.
- Ideas from [ebook2audiobook](https://github.com/DrewThomasson/ebook2audiobook) (Apache-2.0, ideas only, no code copied):
  - `tools/check_audiobook_hallucinations.py`: transcribes each sentence of a finished audiobook back to text and compares it with the source text; reports babble, repeated or skipped words and sentences far too long or short; never changes the audio. It uses `facebook/mms-1b-all` (about 4 GB).
  - It writes a `.vtt` subtitle file beside each audiobook, one cue per sentence.
  - It accepts markup in the text: `[break]`, `[pause]`, `[pause:N]`.
- Today `texto_para_mp3_kokoro.py` puts a fixed pause (`--pausa`, 0.7 s) between paragraphs and writes no timing information.
- Kokoro is not autoregressive like XTTS, so it hallucinates less; the check still catches mispronounced names, skipped words and text problems.

## Goal
Each chapter MP3 gets a `.vtt` with one cue per sentence, the text can carry pause marks, and an optional check job lists the sentences that do not sound like their text, so the owner listens only to those.

## Out of scope
Fixing the audio automatically. Emotion or voice switching tags.

## Owner concern (2026-12-21), to settle before building
- The speech recognizer (Whisper) can invent or drop words. The check must only **compare** what it heard with the book text and list suspicious sentences. It must **never** change the book text, never suggest replacement words on its own and never write into `texto/` or `text/`. Any correction is made by the owner in the review screen, with the book (or the PDF page) as the source of truth. Corrections of terms must match what the book says, not what the recognizer heard.
- Open: how names (Rogójin, Liébediev) are treated, since recognizers misspell them.

## Owner decisions
- [x] D1. Speech recognizer (owner, 2026-12-22): Whisper through `faster-whisper`; the owner picks Small or Medium on the page, Medium by default. Models are downloaded by `./run.sh` (option C: once, into the `models` volume, pinned revisions checked by hash; `WHISPER_MODELS` in `.env` lists the sizes), so nobody downloads by hand and the app stays offline.
- [x] D3. Audio check (owner, 2026-12-22): dropped. Nearly every difference it listed was Whisper's own spelling (digits for numbers, hyphens, words that sound alike, names), so the list did not help; Whisper stays only to time the sentences for read along. The report, its route, the `checkIssues` field, the report panel and the model picker were removed; the job keeps its name `check` (no database migration) and uses small, or medium when only medium is downloaded. A later idea, not planned: narration that writes the timing itself, so Whisper is needed only for older chapters.
- [x] D2. Pause mark syntax (owner accepted, 2026-12-23; built later): `[pausa]` (1.2 s), `[pausa:N]` (N seconds, 0.1 to 10), `[respiro]` (0.4 s), each on its own line or inside a paragraph.

## Proposal
- Narration: split each paragraph into sentences, synthesize, keep the length of each piece and write `<chapter>.vtt` (WEBVTT, `HH:MM:SS.mmm --> HH:MM:SS.mmm`, one cue per sentence, numbered `paragraph.sentence`).
- Pause marks: parsed by the narration script, removed from the spoken text, turned into silence; unknown marks are an error listed before narrating (never read aloud).
- Check job (`check`): transcribe each cue's audio window, normalize both texts (lowercase, no punctuation, numbers as words), compare by word level edit distance; thresholds from the book's own medians (as ebook2audiobook does). Output `<chapter>.check.json` with sentence id, expected text, heard text and the kind of problem. The interface lists them with a play button at that time.
- The check model goes in the `models` volume (spec 016) and is downloaded once.

## Acceptance criteria
- Chapter 1 regenerated gets a `.vtt` whose cue times match the audio (spot check of 5 sentences in a player).
- A text with `[pausa:2]` gives a 2 s silence there and the word "pausa" is never spoken.
- The check on chapter 1 runs in a measured time (record it) and a deliberately broken test (a sentence whose text was changed after narration) is flagged.

## Tasks
- [x] T1. Sentence split and timing: `scripts/check_audio.py` writes `chapterNN.timing.json` from the Whisper word times (for chapters narrated before and after; read along of spec 027 uses it).
- [ ] T2. Pause marks.
- [x] T3. Measure Whisper `small` and `medium` on chapter 1 (speed and flags). Done 2026-12-22, see the log; owner answers D1 (default model) with the numbers.
- [x] T4. (Report dropped by D3; the job now writes only the timing, offered as "Preparar o acompanhamento da leitura" in the reader's Áudio menu.) Check job and report; shown on the reader page (spec 027): "Conferir com o Whisper" with the model choice, "Conferência: N diferença(s)" panel with "Ouvir aqui" for each difference.
- [ ] T5. Document in `scripts/README.md`; credit the idea to ebook2audiobook in `README.md`.

## Risks
- Recognizers miss short words and proper names (Rogójin, Liébediev): judge by thresholds, accept false alarms, let the owner mark a sentence as fine.
- Time: the check may take hours for a whole book; it is optional and runs as a background job.

## Log
- 2026-12-21: spec created from the ideas the owner chose from ebook2audiobook.
- 2026-12-21: deferred by the owner. Nothing built. The `models` volume of spec 016 does not need Whisper yet.
- 2026-12-22: built on `feat/reader-interface`: `faster-whisper` 1.2.1 in the image, `api/audiobooks/fetch_models.py` and `model_files.json` (pinned revisions and hashes; `./run.sh` and `./run.sh models`), job kind `check` in the worker (per chapter, progress, cancel, 4 h limit), `scripts/check_audio.py` (difflib alignment of the heard words with the text; report and sentence timing next to the MP3), routes `GET .../chapters/{n}/check`, `.../timing` and `/api/whisper-models`, chapter fields `checkIssues` and `hasTiming`; deleting a chapter's audio removes its results. Reader page: model choice, check button, report panel. pytest 166 and Vitest 45 passed. T3 (speed of small and medium on chapter 1) next, on the real models.
- 2026-12-22: T3 measured on chapter 1 (22 min 42 s of audio, 4083 words; CPU, int8, beam 5; jobs 6 and 7):
  - small: 10 min 37 s (about half the audio length); 3779 words match (92.6 %); 232 differences (200 changed, 23 missing, 9 extra).
  - medium: 44 min 10 s (about twice the audio length, 4.2 times small); 3850 words match (94.3 %); 179 differences (149 changed, 20 missing, 10 extra).
  - Most differences are Whisper's, not the narration's: Russian names spelled another way (Rogójin as "Rogógin", Filíppovna as "Filipovna", Míchkin as "Mishkin"), numbers heard as digits ("vinte e sete" as "27"), words that sound alike ("por que"/"porque", "há"/"a", "hum"/"um", "oh"/"ou", "A manhã"/"Amanhã", "nem um"/"nenhum") and short articles ("a", "o") not heard. Medium has fewer of these (names and words that sound alike), not more real findings.
  - A likely real one, found by both models: around 6 min 20 s (380 s) the audio says only "gener" where the text reads "generala Iepántchina então a sua trouxa se torna de imediato um objeto de peso" (a part of a sentence Kokoro may have skipped). The owner listens with "Ouvir aqui".
  - Next idea: filter the known kinds of false alarm (similar spelling of names, digits for numbers, words that sound alike, one short word) into a "probably Whisper" group, and show first the differences of several words.
- 2026-12-22: D3, the audio check is dropped (owner). `scripts/check_audio.py` writes only `chapterNN.timing.json`; removed: the report route `GET .../chapters/{n}/check`, the chapter field `checkIssues`, the report panel, the "Conferência: N diferença(s)" button and the model picker in the reader; kept: `GET .../timing`, `GET /api/whisper-models` (the reader offers the timing job only when a model is downloaded) and the job kind `check`. Deleting a chapter's audio still removes an old `chapterNN.check.json`. pytest 167 and Vitest 59 passed; Playwright + axe on the reader's Áudio menu at 1366 (light and dark) and 390 px: no violations, no console errors.
