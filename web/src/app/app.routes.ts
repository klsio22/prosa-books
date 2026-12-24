import { Routes } from '@angular/router';

export const routes: Routes = [
  {
    path: '',
    title: 'Prosa Books: biblioteca',
    loadComponent: () => import('./features/library/library').then((m) => m.Library),
  },
  {
    path: 'adicionar',
    title: 'Prosa Books: adicionar livro',
    loadComponent: () => import('./features/add/add').then((m) => m.AddBook),
  },
  {
    path: 'livro/:slug',
    title: 'Prosa Books: ajustes do livro',
    loadComponent: () => import('./features/book/book').then((m) => m.BookPage),
  },
  {
    path: 'ler/:slug',
    title: 'Prosa Books: leitura',
    loadComponent: () => import('./features/reader/reader').then((m) => m.Reader),
  },
  { path: '**', redirectTo: '' },
];
