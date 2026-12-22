import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
import { STRINGS } from '../strings';
import { BOOKS } from './mockup-data';

@Component({
  selector: 'app-mockup-library',
  imports: [RouterLink],
  templateUrl: './library.html',
  styleUrl: './library.css',
})
export class MockupLibrary {
  protected readonly text = STRINGS.mockup;
  protected readonly books = BOOKS;
}
