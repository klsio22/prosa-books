# 020: Audio check, sentence subtitles and pause marks

Status: DEFERRED (2026-12-22). Owner (2026-12-22): sentence subtitles (`.vtt`) are dropped; pause marks and the Whisper check stay and come after the usability work. Before: postponed on 2026-12-21 to focus on the architecture and the interface.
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
- [ ] D1. Speech recognizer. Recommendation: Whisper through `faster-whisper` (MIT), model `small` or `medium` on CPU, which knows Portuguese and is far smaller than the 4 GB MMS model. Measure its speed on chapter 1 before deciding the default.
- [ ] D2. Pause mark syntax. Recommendation: `[pausa]` (1.2 s), `[pausa:N]` (N seconds, 0.1 to 10), `[respiro]` (0.4 s), each on its own line or inside a paragraph.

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
- [ ] T1. Sentence split and timing writing in the narration script. Dropped as subtitles (owner, 2026-12-22), back the same day as the timing file of read along (spec 027 T1b).
- [ ] T2. Pause marks.
- [ ] T3. Measure Whisper `small` and `medium` on chapter 1 (speed and flags); owner answers D1.
- [ ] T4. Check job and report; list in the interface (spec 022).
- [ ] T5. Document in `scripts/README.md`; credit the idea to ebook2audiobook in `README.md`.

## Risks
- Recognizers miss short words and proper names (Rogójin, Liébediev): judge by thresholds, accept false alarms, let the owner mark a sentence as fine.
- Time: the check may take hours for a whole book; it is optional and runs as a background job.

## Log
- 2026-12-21: spec created from the ideas the owner chose from ebook2audiobook.
- 2026-12-21: deferred by the owner. Nothing built. The `models` volume of spec 016 does not need Whisper yet.
