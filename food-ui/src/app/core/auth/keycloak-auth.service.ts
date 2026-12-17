import { Injectable } from '@angular/core';
import Keycloak from 'keycloak-js';

interface FoodDeliveryRuntimeConfig {
  keycloakUrl?: string;
  keycloakRealm?: string;
  keycloakClientId?: string;
}

@Injectable({ providedIn: 'root' })
export class KeycloakAuthService {
  private client?: Keycloak;

  async initialize(): Promise<boolean> {
    let runtimeConfig: FoodDeliveryRuntimeConfig = {};
    try {
      const response = await fetch('/config.json', { cache: 'no-store' });
      if (response.ok) {
        runtimeConfig = await response.json() as FoodDeliveryRuntimeConfig;
      }
    } catch {
      // Keep local-development defaults when the optional runtime config is unavailable.
    }

    this.client = new Keycloak({
      url: runtimeConfig.keycloakUrl ?? 'http://localhost:8080',
      realm: runtimeConfig.keycloakRealm ?? 'food-delivery',
      clientId: runtimeConfig.keycloakClientId ?? 'food-delivery-ui',
    });

    return this.client.init({
      onLoad: 'check-sso',
      pkceMethod: 'S256',
      checkLoginIframe: false,
      silentCheckSsoRedirectUri: window.location.origin + '/assets/silent-check-sso.html',
    });
  }

  get authenticated(): boolean { return this.client?.authenticated === true; }
  get username(): string | undefined {
    return this.client?.tokenParsed?.['preferred_username'] as string | undefined;
  }
  get roles(): string[] {
    return (this.client?.tokenParsed?.['realm_access'] as { roles?: string[] } | undefined)?.roles ?? [];
  }

  async login(): Promise<void> {
    if (!this.client) throw new Error('Keycloak client has not been initialized.');
    await this.client.login({ redirectUri: window.location.href });
  }

  async logout(): Promise<void> {
    if (!this.client) return;
    await this.client.logout({ redirectUri: window.location.origin });
  }

  async getValidToken(): Promise<string | undefined> {
    const client = this.client;
    if (!client || !this.authenticated) return undefined;
    try {
      await client.updateToken(30);
      return client.token;
    } catch {
      await this.logout();
      return undefined;
    }
  }

  hasAnyRole(required: string[]): boolean {
    return required.length === 0 || required.some(role => this.roles.includes(role));
  }
}
