#!/usr/bin/env python3
"""Check a narrated chapter against its text with Whisper, and time each sentence (spec 020).

Usage (inside the app image, where faster-whisper and the models are):
  python -I scripts/check_audio.py chapter01.mp3 chapter01.txt --model /models/whisper/medium \
      --report chapter01.check.json --timing chapter01.timing.json [--progress]

Whisper listens to the audio (Portuguese, with the time of each word). The words heard are
aligned with the words of the text (difflib, after lowercasing and removing punctuation):
- the report lists the places where they differ (words missing in the audio, words changed,
  words added), with the time in the audio, so the owner can listen to them;
- the timing file gives the start and end of every sentence of the text, for read along
  (spec 027). Sentences whose words were not heard get times between their neighbours.
The text is never changed. With --progress, prints "@progresso <percent>" lines.
"""

import argparse
import difflib
import json
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

SENTENCE_END = re.compile(r"(?<=[.!?…])[»”\"')\]]*\s+")
WORD = re.compile(r"\w+(?:[-'’]\w+)*", re.UNICODE)
MAX_ISSUES = 500
FFMPEG = shutil.which("ffmpeg") or "/usr/bin/ffmpeg"


def norm(word: str) -> str:
    """Lowercase, no accents: 'Míchkin' and 'michkin' are the same word for the comparison."""
    plain = unicodedata.normalize("NFD", word.lower())
    return "".join(c for c in plain if unicodedata.category(c) != "Mn")


def split_text(text: str) -> tuple[list[dict], list[tuple[int, str]]]:
    """Sentences (paragraph, index, text) and every word with the sentence it belongs to."""
    sentences: list[dict] = []
    words: list[tuple[int, str]] = []
    for p, paragraph in enumerate(line.strip() for line in text.splitlines()):
        if not paragraph:
            continue
        for s, sentence in enumerate(x for x in SENTENCE_END.split(paragraph) if x.strip()):
            index = len(sentences)
            sentences.append({"p": p, "s": s, "text": sentence.strip()})
            words.extend((index, w) for w in WORD.findall(sentence))
    return sentences, words


def decode(audio: Path):
    """16 kHz mono float samples, decoded by ffmpeg (faster-whisper's own decoder needs an older PyAV)."""
    import numpy as np

    raw = subprocess.run(  # noqa: S603 (fixed program, argument list, no shell)
        [FFMPEG, "-nostdin", "-v", "error", "-i", str(audio), "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
        capture_output=True,
        check=True,
        timeout=600,
    ).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def transcribe(audio: Path, model_dir: Path, progress: bool) -> list[dict]:
    from faster_whisper import WhisperModel  # only in the app image

    model = WhisperModel(str(model_dir), device="cpu", compute_type="int8")
    segments, info = model.transcribe(
        decode(audio), language="pt", word_timestamps=True, beam_size=5, vad_filter=False
    )
    heard: list[dict] = []
    last = -1
    for segment in segments:
        for w in segment.words or []:
            for token in WORD.findall(w.word):
                heard.append({"w": token, "start": round(w.start, 2), "end": round(w.end, 2)})
        if progress and info.duration:
            pct = min(99, int(segment.end / info.duration * 100))
            if pct != last:
                print(f"@progresso {pct}", flush=True)
                last = pct
    return heard


def align(
    sentences: list[dict], words: list[tuple[int, str]], heard: list[dict]
) -> tuple[list[dict], list[dict]]:
    """(issues, timing) from the text words and the heard words."""
    a = [norm(w) for _, w in words]
    b = [norm(h["w"]) for h in heard]
    matcher = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    starts: dict[int, float] = {}
    ends: dict[int, float] = {}
    issues: list[dict] = []
    for op, i1, i2, j1, j2 in matcher.get_opcodes():
        if op == "equal":
            for k in range(i2 - i1):
                sentence = words[i1 + k][0]
                starts.setdefault(sentence, heard[j1 + k]["start"])
                ends[sentence] = heard[j1 + k]["end"]
            continue
        # Time of the difference: the heard words, or the point where they should have been.
        at = heard[j1]["start"] if j1 < len(heard) else (heard[-1]["end"] if heard else 0.0)
        issues.append(
            {
                "kind": {"replace": "changed", "delete": "missing", "insert": "extra"}[op],
                "text": " ".join(w for _, w in words[i1:i2]),
                "heard": " ".join(h["w"] for h in heard[j1:j2]),
                "start": at,
                "sentence": words[i1][0] if i1 < len(words) else (words[-1][0] if words else 0),
            }
        )
    timing = []
    known = sorted(starts)
    total = heard[-1]["end"] if heard else 0.0
    for index, sentence in enumerate(sentences):
        start = starts.get(index)
        if start is None:  # not heard: between the neighbours that were
            before = [k for k in known if k < index]
            start = ends[before[-1]] if before else 0.0
        timing.append({**sentence, "start": round(start, 2)})
    for k, item in enumerate(timing):
        item["end"] = timing[k + 1]["start"] if k + 1 < len(timing) else round(total, 2)
        item["end"] = max(item["end"], item["start"])
    return issues[:MAX_ISSUES], timing


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("audio", type=Path)
    ap.add_argument("text", type=Path)
    ap.add_argument("--model", type=Path, required=True, help="faster-whisper model folder")
    ap.add_argument("--report", type=Path, required=True)
    ap.add_argument("--timing", type=Path, required=True)
    ap.add_argument("--progress", action="store_true")
    args = ap.parse_args()
    for path in (args.audio, args.text, args.model):
        if not path.exists():
            print(f"Não encontrado: {path.name}", file=sys.stderr)
            return 1
    sentences, words = split_text(args.text.read_text(encoding="utf-8"))
    if not words:
        print("O texto está vazio.", file=sys.stderr)
        return 1
    heard = transcribe(args.audio, args.model, args.progress)
    issues, timing = align(sentences, words, heard)
    matched = len(words) - sum(len(i["text"].split()) for i in issues if i["kind"] != "extra")
    report = {
        "version": 1,
        "audio": args.audio.name,
        "model": args.model.name,
        "words": len(words),
        "heard": len(heard),
        "matched": max(0, matched),
        "issues": issues,
    }
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    timing_doc = {"version": 1, "audio": args.audio.name, "model": args.model.name, "sentences": timing}
    args.timing.write_text(json.dumps(timing_doc, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(issues)} diferença(s) em {len(words)} palavras.", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
