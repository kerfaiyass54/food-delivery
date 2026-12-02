import { Injectable } from '@angular/core';
import Keycloak, { KeycloakInstance } from 'keycloak-js';

@Injectable({ providedIn: 'root' })
export class KeycloakAuthService {
  private readonly client: KeycloakInstance = new Keycloak({
    url: 'http://localhost:8080',
    realm: 'food-delivery',
    clientId: 'food-delivery-ui',
  });

  async initialize(): Promise<boolean> {
    return this.client.init({
      onLoad: 'check-sso',
      pkceMethod: 'S256',
      checkLoginIframe: false,
      silentCheckSsoRedirectUri: window.location.origin + '/assets/silent-check-sso.html',
    });
  }

  get authenticated(): boolean { return this.client.authenticated === true; }
  get username(): string | undefined { return this.client.tokenParsed?.['preferred_username'] as string | undefined; }
  get roles(): string[] {
    return (this.client.tokenParsed?.['realm_access'] as { roles?: string[] } | undefined)?.roles ?? [];
  }

  async login(): Promise<void> { await this.client.login({ redirectUri: window.location.href }); }
  async logout(): Promise<void> { await this.client.logout({ redirectUri: window.location.origin }); }
  async getValidToken(): Promise<string | undefined> {
    if (!this.authenticated) return undefined;
    try {
      await this.client.updateToken(30);
      return this.client.token;
    } catch {
      await this.logout();
      return undefined;
    }
  }
  hasAnyRole(required: string[]): boolean {
    return required.length === 0 || required.some(role => this.roles.includes(role));
  }
}