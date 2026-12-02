import { ApplicationConfig, provideAppInitializer, inject, provideBrowserGlobalErrorListeners } from '@angular/core';
import { provideRouter } from '@angular/router';
import { provideHttpClient, withInterceptors } from '@angular/common/http';
import { routes } from './app.routes';
import { KeycloakAuthService } from './core/auth/keycloak-auth.service';
import { authInterceptor } from './core/auth/auth.interceptor';
export const appConfig: ApplicationConfig = {
 providers:[provideBrowserGlobalErrorListeners(),provideRouter(routes),provideHttpClient(withInterceptors([authInterceptor])),provideAppInitializer(()=>inject(KeycloakAuthService).initialize())]
};