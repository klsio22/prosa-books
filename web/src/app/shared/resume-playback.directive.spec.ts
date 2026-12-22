import { Component } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { PlaybackService } from '../core/playback.service';
import { ResumePlayback } from './resume-playback.directive';

@Component({
  imports: [ResumePlayback],
  template: `<audio appResume book="livro" file="capitulo01.mp3" [startAt]="750"></audio>`,
})
class Host {}

describe('ResumePlayback', () => {
  function setup() {
    const playback = { saveLocal: vi.fn(), saveRemote: vi.fn(), clear: vi.fn() };
    TestBed.configureTestingModule({ imports: [Host], providers: [{ provide: PlaybackService, useValue: playback }] });
    const fixture = TestBed.createComponent(Host);
    fixture.detectChanges();
    const audio = fixture.nativeElement.querySelector('audio') as HTMLAudioElement;
    Object.defineProperty(audio, 'duration', { value: 1362, configurable: true });
    return { audio, playback };
  }

  it('seeks to the saved second when the file loads', () => {
    const { audio } = setup();
    audio.dispatchEvent(new Event('loadedmetadata'));
    expect(audio.currentTime).toBe(750);
  });

  it('saves on pause and clears at the end', () => {
    const { audio, playback } = setup();
    audio.currentTime = 800;
    audio.dispatchEvent(new Event('pause'));
    expect(playback.saveLocal).toHaveBeenCalledWith('livro', 'capitulo01.mp3', 800, 1362);
    expect(playback.saveRemote).toHaveBeenCalledWith('livro', 'capitulo01.mp3', 800, 1362, false);
    audio.dispatchEvent(new Event('ended'));
    expect(playback.clear).toHaveBeenCalledWith('livro', 'capitulo01.mp3');
  });

  it('saves while playing, throttled', () => {
    const { audio, playback } = setup();
    audio.currentTime = 10;
    audio.dispatchEvent(new Event('timeupdate'));
    audio.dispatchEvent(new Event('timeupdate'));
    expect(playback.saveLocal).toHaveBeenCalledTimes(1);
    expect(playback.saveRemote).toHaveBeenCalledTimes(1);
  });
});
