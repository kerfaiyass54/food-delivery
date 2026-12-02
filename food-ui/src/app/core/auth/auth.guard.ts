import { inject } from '@angular/core';
import { CanActivateFn, CanActivateChildFn, Router } from '@angular/router';
import { KeycloakAuthService } from './keycloak-auth.service';

export const authGuard: CanActivateFn = async route => {
  const auth = inject(KeycloakAuthService);
  const router = inject(Router);
  if (!auth.authenticated) { await auth.login(); return false; }
  const roles = (route.data?.['roles'] as string[] | undefined) ?? [];
  return auth.hasAnyRole(roles) ? true : router.parseUrl('/forbidden');
};

export const authChildGuard: CanActivateChildFn = async childRoute => {
  const auth = inject(KeycloakAuthService);
  const router = inject(Router);
  if (!auth.authenticated) { await auth.login(); return false; }
  const roles = (childRoute.data?.['roles'] as string[] | undefined) ?? [];
  return auth.hasAnyRole(roles) ? true : router.parseUrl('/forbidden');
};