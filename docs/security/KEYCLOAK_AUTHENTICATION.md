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
All seven Python FastAPI HTTP services now have fail-closed JWT middleware and role/resource-claim checks on their business endpoints. Configure each service's issuer and dedicated audience before enabling it; missing configuration intentionally returns 503. Do not expose a service until its Keycloak audience mapper and required identity claims are configured.

## Production checklist
- HTTPS only; exact redirect URIs and web origins, no wildcards.
- Keep service-account secrets in a secret manager and rotate them.
- Confirm real access tokens contain the expected audience and realm roles.
- Add record-level ownership checks (role membership alone does not prove a user owns a client, restaurant, order or delivery).
- Add rate limiting and audit logging for sensitive operations.

## Python FastAPI services

All seven Python HTTP services use a fail-closed JWT middleware. It verifies RS256 signatures against the realm JWKS, exact issuer, configured audience, required `sub`/`exp` claims and token lifetime. Health probes and CORS preflight are the only anonymous HTTP paths. A missing issuer/audience is a service configuration error (503), never an authentication bypass.

Set these variables separately for every Python service:
- `KEYCLOAK_ISSUER=https://<keycloak-host>/realms/food-delivery`
- `KEYCLOAK_AUDIENCE=<the dedicated audience for that service>`
- Optional `KEYCLOAK_JWKS_URL=<issuer>/protocol/openid-connect/certs`

Recommended dedicated API audiences:
- `food-delivery-command-descriptions-api`
- `food-delivery-event-recommendation-api`
- `food-delivery-meal-planner-api`
- `food-delivery-owner-meal-recommendation-api`
- `food-delivery-food-intelligence-api`
- `food-delivery-restaurant-analysis-api`
- `food-delivery-delivery-movement-api`

Add an Audience mapper for each API to the UI client's access-token scope (or use an explicitly designed API-gateway token exchange). Each service validates only its own audience. Do not accept ID tokens as API bearer tokens.

## Resource ownership claims

Configure Keycloak user attributes and access-token protocol mappers for these claims. Emit them as top-level access-token claims, not ID-token-only claims:
- `client_id` for client users
- `owner_id` for restaurant owners
- `chef_id` for chefs
- `delivery_man_id` for delivery personnel
- `restaurant_id` only for principals explicitly authorized to manage that restaurant (used by the restaurant-analysis service)

The values must be provisioned by trusted identity administration after linking the Keycloak subject to the corresponding database record. Never let the browser set or update these attributes. Use string values containing the corresponding positive database ID. The .NET API compares client/owner/chef/delivery-man claims with route IDs and additionally checks restaurant ownership in PostgreSQL for restaurant-management endpoints. Python services apply role and claim checks to their business routes.

The identity database should retain a unique mapping from Keycloak `sub` to the local user and role-specific record IDs. Enforce uniqueness for each mapping and audit changes. If a token lacks the required claim, the service denies access; it must not fall back to a caller-supplied ID.

## Local development and deployment

Set the variables in each service's own environment or secret store. Do not commit .env files, access tokens, client secrets, private keys or production JWKS material. Local HTTP Keycloak metadata may be used only in development; production must use HTTPS. Configure CORS to allow the Authorization header, but remember CORS is not an authorization control.

Set `APP_ENV=production` or `ENVIRONMENT=Production` for Python services. The middleware rejects HTTP issuer/JWKS URLs in production. The .NET APIs reject HTTP Keycloak metadata outside Development, and the Identity Admin client rejects a non-HTTPS Keycloak Admin URL outside Development.

The .NET Event Recommendation integration forwards the already validated caller's bearer token to the Python endpoint because this synchronous call needs delegated client identity. It refuses to forward that token over HTTP outside Development. Do not use this forwarding pattern for background workers.

Production data connections must also use verified TLS: PostgreSQL `sslmode=verify-full` (or equivalent driver settings), MongoDB TLS with certificate validation, Elasticsearch HTTPS with certificate validation, and Redis TLS if Redis is enabled. Keep these services on private networks, use least-privilege database users, rotate credentials and never log connection strings or bearer tokens.


Kafka consumers and background workers are not protected by HTTP middleware. The .NET Confluent clients and the Python aiokafka clients now support environment-driven TLS/SASL configuration. In production, the application refuses to start Kafka clients without encrypted transport (`SASL_SSL` or `SSL`). Configure:
- .NET: `Kafka__SecurityProtocol=SaslSsl`, `Kafka__SaslMechanism=ScramSha512` (or broker-supported mechanism), `Kafka__SaslUsername`, `Kafka__SaslPassword`, and optionally `Kafka__SslCaLocation`.
- Python: `APP_ENV=production`, `KAFKA_SECURITY_PROTOCOL=SASL_SSL`, `KAFKA_SASL_MECHANISM=SCRAM-SHA-512`, `KAFKA_SASL_USERNAME`, `KAFKA_SASL_PASSWORD`, and optionally `KAFKA_SSL_CA_FILE`.

Create broker-side least-privilege ACLs per producer/consumer identity and topic; isolate request, response and dead-letter topics; validate message schemas and reply-topic allowlists. Kafka transport authentication proves the service identity, not the end-user identity. Preserve signed user context only when a consumer genuinely needs delegated user authorization; never treat arbitrary message fields such as `clientId` or `ownerId` as proof of identity.
