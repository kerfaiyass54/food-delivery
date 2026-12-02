import { HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { from, switchMap } from 'rxjs';
import { KeycloakAuthService } from './keycloak-auth.service';

const isProtectedApi = (url: string): boolean =>
  url.startsWith('/api/') ||
  ((url.startsWith('http://localhost:') || url.startsWith('https://localhost:')) && !url.includes(':8080/'));

export const authInterceptor: HttpInterceptorFn = (request, next) => {
  const auth = inject(KeycloakAuthService);
  const isApiRequest = isProtectedApi(request.url);
  if (!isApiRequest) return next(request);
  return from(auth.getValidToken()).pipe(
    switchMap(token => next(token
      ? request.clone({ setHeaders: { Authorization: `Bearer ${token}` } })
      : request))
  );
};