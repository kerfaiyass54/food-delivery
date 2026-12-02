# Keycloak authentication and authorization

## Identity provider
Use the `food-delivery` Keycloak realm. The Angular app is a public OIDC client using Authorization Code Flow with PKCE S256. Never place a client secret in the browser.

## Clients and audiences
Create:
- Public client `food-delivery-ui`: Standard Flow enabled, PKCE S256, exact Angular redirect URIs and web origins.
- Confidential service-account client `food-delivery-identity-admin`: used only by FoodDelivery.Identity.Api for Keycloak Admin REST calls.
- API audiences `food-delivery-api` and `food-delivery-identity-api`. Add an Audience protocol mapper/client scope so each access token contains the matching audience in `aud`.

Realm issuer must match `Authentication:Keycloak:Authority` exactly:
`http://localhost:8080/realms/food-delivery` for local development.
The API audience must match `Authentication:Keycloak:Audience`. Production must use HTTPS and `RequireHttpsMetadata=true`.

## Roles
Create realm roles: `admin`, `owner`, `chef`, `client`, `delivery-man`.
FoodDelivery.Api applies authenticated-user fallback plus controller/action policies. Identity management endpoints are admin-only. Route guards are only a UI convenience; APIs enforce access independently.

## Browser token lifecycle
- Keycloak JS performs Authorization Code + PKCE.
- Access tokens are kept in memory, not localStorage/sessionStorage.
- The HTTP interceptor calls `updateToken(30)` before sending protected API requests.
- If renewal fails, the local session is cleared and the user is sent through Keycloak logout/login again.
- Logout uses Keycloak's end-session flow.
- Configure a short access-token lifespan (5–10 minutes) in Keycloak. APIs validate signature, issuer, audience and `exp` on every request.

## .NET API configuration
Set values using environment variables or user-secrets:
- `Authentication__Keycloak__Authority`
- `Authentication__Keycloak__Audience`
- `Authentication__Keycloak__RequireHttpsMetadata`
- `ConnectionStrings__FoodDelivery`
- `Keycloak__ClientSecret` for the separate Identity Admin client.

The JwtBearer handler reads Keycloak signing keys from realm metadata/JWKS and validates RS256 signatures, issuer, audience and lifetime. It maps Keycloak `realm_access.roles` to authorization role claims. 401 means missing/invalid/expired token; 403 means authenticated but insufficient role.

## Service-to-service authentication
Background workers and internal service calls must use a dedicated confidential client with client-credentials flow and narrowly scoped service roles/audiences. Do not reuse the Angular public client secret and do not forward a user's bearer token to workers unless delegated user context is required.

## Python API status
The Python FastAPI services are not yet wired to the JWT dependency in this branch. Before exposing them directly, apply the same issuer/JWKS/audience/expiration validation to their business routers, leaving only health endpoints anonymous. Until then, keep them private behind an authenticated .NET service or gateway; do not treat CORS or network location as authentication.

## Production checklist
- HTTPS only; exact redirect URIs and web origins, no wildcards.
- Keep service-account secrets in a secret manager and rotate them.
- Confirm real access tokens contain the expected audience and realm roles.
- Add record-level ownership checks (role membership alone does not prove a user owns a client, restaurant, order or delivery).
- Add rate limiting and audit logging for sensitive operations.
