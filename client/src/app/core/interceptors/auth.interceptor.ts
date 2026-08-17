import { HttpInterceptorFn, HttpStatusCode } from '@angular/common/http';
import { inject } from '@angular/core';
import { Router } from '@angular/router';
import { catchError, throwError } from 'rxjs';

export const authInterceptor: HttpInterceptorFn = (req, next) => {
  const router = inject(Router);

  // Never attach credentials to presigned S3 URLs — S3 signs specific headers
  // and an extra Authorization / cookie causes SignatureDoesNotMatch.
  const isS3Request = req.url.includes('amazonaws.com');

  const outgoing = isS3Request
    ? req
    : req.clone({ withCredentials: true });

  return next(outgoing).pipe(
    catchError((err) => {
      const isAuthEndpoint = req.url.includes('/auth/login') || req.url.includes('/auth/register');
      if (err?.status === HttpStatusCode.Unauthorized && !isAuthEndpoint) {
        router.navigate(['/auth/login']);
      }
      return throwError(() => err);
    }),
  );
};

