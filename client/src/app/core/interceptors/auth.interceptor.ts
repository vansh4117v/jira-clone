import { HttpInterceptorFn, HttpStatusCode } from '@angular/common/http';
import { inject } from '@angular/core';
import { Router } from '@angular/router';
import { catchError, throwError } from 'rxjs';

export const authInterceptor: HttpInterceptorFn = (req, next) => {
  const token = localStorage.getItem('jira_token');
  const router = inject(Router);

  // Never attach our Authorization header to presigned S3 URLs —
  // S3 signs specific headers and an extra Authorization causes SignatureDoesNotMatch.
  const isS3Request = req.url.includes('amazonaws.com');

  const outgoing = token && !isS3Request
    ? req.clone({ setHeaders: { Authorization: `Bearer ${token}` } })
    : req;

  return next(outgoing).pipe(
    catchError((err) => {
      const isAuthEndpoint = req.url.includes('/auth/login') || req.url.includes('/auth/register');
      if (err?.status === HttpStatusCode.Unauthorized && !isAuthEndpoint) {
        localStorage.removeItem('jira_token');
        router.navigate(['/auth/login']);
      }
      return throwError(() => err);
    }),
  );
};
