// Sample data for the static mockup (spec 022 T1). Page ranges come from the book map;
// no text of the book is used here: the review panel shows placeholder text written for the mockup.

export type TextStatus = 'none' | 'extracted' | 'reviewed';
export type TrackState = 'done' | 'running' | 'queued' | 'failed';

export interface MockChapter {
  number: number;
  name: string;
  firstPage: number;
  lastPage: number;
  words: number | null;
  text: TextStatus;
  selected: boolean;
}

export interface MockTrack {
  chapter: number;
  /** MP3 name in <book>/audio/capitulos/, when it exists. */
  file?: string;
  state: TrackState;
  minutes: string;
  progress: number;
}

export interface MockBook {
  slug: string;
  title: string;
  author: string;
  kind: string;
  pages: number;
  chapters: number;
  chaptersWithAudio: number;
  audio: string;
}

export interface MockVoice {
  id: string;
  name: string;
  description: string;
}

/** Words per minute of audio measured on chapter 1 (4258 words, 22 min 42 s). */
export const WORDS_PER_MINUTE = 188;
/** Kokoro speed on this CPU (audio seconds per second of work), measured 2026-12-21. */
export const KOKORO_SPEED = 1.3;

export const BOOKS: MockBook[] = [
  {
    slug: 'o-idiota',
    title: 'O Idiota',
    author: 'Fiódor Dostoiévski',
    kind: 'PDF com texto',
    pages: 989,
    chapters: 50,
    chaptersWithAudio: 1,
    audio: '22 min',
  },
  {
    slug: 'exemplo-epub',
    title: 'Livro de exemplo',
    author: 'Autor de exemplo',
    kind: 'EPUB',
    pages: 0,
    chapters: 12,
    chaptersWithAudio: 0,
    audio: '0 min',
  },
];

export const CHAPTERS: MockChapter[] = [
  { number: 1, name: 'Parte 1, capítulo I', firstPage: 20, lastPage: 36, words: 4258, text: 'reviewed', selected: false },
  { number: 2, name: 'Parte 1, capítulo II', firstPage: 37, lastPage: 52, words: 3900, text: 'extracted', selected: true },
  { number: 3, name: 'Parte 1, capítulo III', firstPage: 53, lastPage: 72, words: null, text: 'none', selected: true },
  { number: 4, name: 'Parte 1, capítulo IV', firstPage: 73, lastPage: 93, words: null, text: 'none', selected: false },
  { number: 5, name: 'Parte 1, capítulo V', firstPage: 94, lastPage: 118, words: null, text: 'none', selected: false },
  { number: 6, name: 'Parte 1, capítulo VI', firstPage: 119, lastPage: 133, words: null, text: 'none', selected: false },
];

export const TEXT_STATUS_LABEL: Record<TextStatus, string> = {
  none: 'sem texto',
  extracted: 'extraído',
  reviewed: 'revisado',
};

export const TRACK_STATE_LABEL: Record<TrackState, string> = {
  done: 'pronto',
  running: 'gerando',
  queued: 'na fila',
  failed: 'falhou',
};

export const VOICES: MockVoice[] = [
  { id: 'pf_dora', name: 'Dora', description: 'Feminina, clara' },
  { id: 'pm_alex', name: 'Alex', description: 'Masculina, neutra' },
  { id: 'pm_santa', name: 'Santa', description: 'Masculina, grave (usada no capítulo 1)' },
];

export const TRACKS: MockTrack[] = [
  { chapter: 1, file: 'capitulo01.mp3', state: 'done', minutes: '22:42', progress: 100 },
  { chapter: 2, state: 'running', minutes: '20:45', progress: 45 },
  { chapter: 3, state: 'queued', minutes: 'a calcular', progress: 0 },
];

export const FULL_BOOK_FILE = 'o-idiota-completo.mp3';

export const PLACEHOLDER_TEXT = [
  'Aqui aparece o texto do capítulo extraído do PDF, um parágrafo por linha.',
  'Você corrige o que estiver errado olhando a imagem da página ao lado: palavras cortadas, nomes, pontuação.',
  'Ao salvar, a versão anterior fica guardada como cópia de segurança. Quando o capítulo estiver bom, marque como revisado.',
].join('\n\n');

export const REMOVED_LINES = ['Cabeçalho da página: título do livro', 'Número da página: 37', 'Rodapé da edição'];

export function minutesFor(words: number): number {
  return Math.round(words / WORDS_PER_MINUTE);
}

export function formatDuration(totalMinutes: number): string {
  const hours = Math.floor(totalMinutes / 60);
  const minutes = totalMinutes % 60;
  return hours > 0 ? `${hours} h ${minutes} min` : `${minutes} min`;
}
