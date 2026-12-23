import { Routes } from '@angular/router';

export const routes: Routes = [
  {
    path: '',
    title: 'Audiolivros: biblioteca',
    loadComponent: () => import('./features/library/library').then((m) => m.Library),
  },
  {
    path: 'livro/:slug',
    title: 'Audiolivros: ajustes do livro',
    loadComponent: () => import('./features/book/book').then((m) => m.BookPage),
  },
  {
    path: 'ler/:slug',
    title: 'Audiolivros: leitura',
    loadComponent: () => import('./features/reader/reader').then((m) => m.Reader),
  },
  { path: '**', redirectTo: '' },
];
