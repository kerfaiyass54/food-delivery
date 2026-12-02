import { HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { from, switchMap } from 'rxjs';
import { KeycloakAuthService } from './keycloak-auth.service';

const protectedApiOrigins = ['http://localhost:5000', 'https://localhost:5001', 'http://localhost:8030'];

export const authInterceptor: HttpInterceptorFn = (request, next) => {
  const auth = inject(KeycloakAuthService);
  const isApiRequest = protectedApiOrigins.some(origin => request.url.startsWith(origin));
  if (!isApiRequest) return next(request);
  return from(auth.getValidToken()).pipe(
    switchMap(token => next(token
      ? request.clone({ setHeaders: { Authorization: `Bearer ${token}` } })
      : request))
  );
};