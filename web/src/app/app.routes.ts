import { Routes } from '@angular/router';

// Mockup screens (spec 022 T1) at the real addresses; they become the wired screens later.
export const routes: Routes = [
  {
    path: '',
    title: 'Audiolivros: biblioteca',
    loadComponent: () => import('./mockup/library').then((m) => m.MockupLibrary),
  },
  {
    path: 'livro/:slug',
    title: 'Audiolivros: livro',
    loadComponent: () => import('./mockup/book').then((m) => m.MockupBook),
  },
  { path: '**', redirectTo: '' },
];
