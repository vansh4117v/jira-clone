import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { map, skipWhile, take } from 'rxjs';
import { AuthService } from '../services/auth.service';

export const authGuard: CanActivateFn = () => {
  const authService = inject(AuthService);
  const router = inject(Router);

  // Wait until the /auth/me fetch has settled (initialized$ emits true/false).
  // Skips the very first null emitted before fetchCurrentUser resolves.
  return authService.initialized$.pipe(
    skipWhile((ready) => !ready),
    take(1),
    map(() => {
      if (authService.isLoggedIn()) {
        return true;
      }
      return router.createUrlTree(['/auth/login']);
    }),
  );
};

