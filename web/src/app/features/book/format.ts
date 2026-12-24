import { BookKind } from '../../core/books.service';

/** Words per minute of audio, measured on chapter 1 (4258 words, 22 min 42 s). */
export const WORDS_PER_MINUTE = 188;
/** Kokoro speed on this CPU (seconds of audio per second of work), measured 2026-12-21. */
export const KOKORO_SPEED = 1.3;

export const KIND_LABEL: Record<BookKind, string> = {
  'pdf-text': 'PDF com texto',
  'pdf-scan': 'PDF escaneado: OCR',
  epub: 'EPUB',
};

export const VOICES = [
  { id: 'pf_dora', name: 'Dora', description: 'Feminina' },
  { id: 'pm_alex', name: 'Alex', description: 'Masculina' },
  { id: 'pm_santa', name: 'Santa', description: 'Masculina' },
] as const;

const ROMAN = ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X'];

export function partLabel(part: number): string {
  return `Parte ${ROMAN[part] ?? part}`;
}

/** The printed title when the book has one (added from the page); numbers in older books. */
export function chapterLabel(part: number, chapter: string, title = ''): string {
  if (title) {
    return part > 1 ? `${partLabel(part)}, ${title}` : title;
  }
  return `${partLabel(part)}, capítulo ${chapter}`;
}

/** 1362 -> "22 min 42 s"; 4000 -> "1 h 06 min". */
export function formatSeconds(total: number): string {
  const seconds = Math.round(total);
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  const s = seconds % 60;
  if (h > 0) {
    return `${h} h ${String(m).padStart(2, '0')} min`;
  }
  return m > 0 ? `${m} min ${String(s).padStart(2, '0')} s` : `${s} s`;
}

export function estimatedAudioSeconds(words: number): number {
  return (words / WORDS_PER_MINUTE) * 60;
}
