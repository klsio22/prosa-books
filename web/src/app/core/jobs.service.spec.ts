import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { Job, JobsService } from './jobs.service';

const JOB: Job = {
  id: 7,
  kind: 'narrate',
  book: 'livro-teste',
  chapters: [2],
  voice: 'pm_santa',
  status: 'queued',
  progress: 0,
  message: 'Na fila',
  error: '',
  cancelRequested: false,
  createdAt: '2026-12-22T00:00:00Z',
  finishedAt: null,
};

describe('JobsService', () => {
  it('creates and cancels narration jobs', () => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    const service = TestBed.inject(JobsService);
    const http = TestBed.inject(HttpTestingController);
    service.narrate('livro-teste', [2], 'pm_santa', 1).subscribe((job) => service.upsert(job));
    const req = http.expectOne('/api/jobs');
    expect(req.request.body).toEqual({ kind: 'narrate', book: 'livro-teste', chapters: [2], voice: 'pm_santa', speed: 1 });
    req.flush(JOB);
    expect(service.jobs().map((j) => j.id)).toEqual([7]);
    service.cancel(7).subscribe();
    expect(http.expectOne('/api/jobs/7/cancel').request.method).toBe('POST');
    http.verify();
  });
});
