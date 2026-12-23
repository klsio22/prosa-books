import { chapterLabel, estimatedAudioSeconds, formatSeconds } from './format';

describe('format helpers', () => {
  it('formats durations', () => {
    expect(formatSeconds(1362)).toBe('22 min 42 s');
    expect(formatSeconds(4000)).toBe('1 h 06 min');
    expect(formatSeconds(9)).toBe('9 s');
  });

  it('labels chapters with the part in roman numerals', () => {
    expect(chapterLabel(2, 'XII')).toBe('Parte II, capítulo XII');
    expect(chapterLabel(1, '3', 'A chegada')).toBe('A chegada');
    expect(chapterLabel(2, '9', 'Capítulo I')).toBe('Parte II, Capítulo I');
  });

  it('estimates audio from words at 188 words per minute', () => {
    expect(Math.round(estimatedAudioSeconds(4258) / 60)).toBe(23);
  });
});
