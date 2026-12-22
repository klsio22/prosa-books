import { HttpInterceptorFn } from '@angular/common/http';

/** Every request that changes something carries the protection header the API requires (spec 016). */
export const writeHeaderInterceptor: HttpInterceptorFn = (req, next) => {
  if (req.method === 'GET' || req.method === 'HEAD') {
    return next(req);
  }
  return next(req.clone({ setHeaders: { 'X-Audiobooks': '1' } }));
};
