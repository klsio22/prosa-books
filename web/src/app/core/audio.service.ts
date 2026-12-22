import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

export interface AudioFile {
  name: string;
  kind: 'chapter' | 'book';
  size: number;
  url: string;
}

/** Finished audio served by the API (read only). */
@Injectable({ providedIn: 'root' })
export class AudioService {
  private readonly http = inject(HttpClient);

  list(slug: string): Observable<AudioFile[]> {
    return this.http.get<AudioFile[]>(`/api/books/${encodeURIComponent(slug)}/audio`);
  }

  sampleUrl(voice: string): string {
    return `/api/voices/${encodeURIComponent(voice)}/sample`;
  }
}
