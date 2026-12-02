# FoodDelivery.Identity.Api

Standalone .NET 6 identity-management API. It uses the existing FoodDelivery PostgreSQL database and the Keycloak instance from FoodDelivery.Api/docker-compose.yml (local default port 8080, Keycloak 26.x).

## Configure
Use a dedicated confidential Keycloak client with service accounts enabled. Grant only the required realm-management permissions (manage-users, view-users, query-users, view-realm). Configure the service-account client secret; do not use or commit an admin password.

Set secrets with user-secrets:
- ConnectionStrings:FoodDelivery
- Keycloak:BaseUrl
- Keycloak:Realm
- Keycloak:ClientId
- Keycloak:ClientSecret

## Run
dotnet user-secrets init
dotnet restore
dotnet ef migrations add InitialIdentitySchema
dotnet ef database update
dotnet run --urls http://localhost:8030

## Endpoints
POST /api/identity/users
GET /api/identity/users/{keycloakUserId}
PUT /api/identity/users/{keycloakUserId}
DELETE /api/identity/users/{keycloakUserId}
PUT /api/identity/users/{keycloakUserId}/roles
PUT /api/identity/users/{keycloakUserId}/password
GET /api/identity/users/{keycloakUserId}/sessions
DELETE /api/identity/users/{keycloakUserId}/sessions/{sessionId}
DELETE /api/identity/users/{keycloakUserId}/sessions

PostgreSQL stores a profile mirror and session snapshots, never passwords. Keycloak is authoritative for credentials and live session state. Updates call Keycloak and then persist the mirror; because PostgreSQL and Keycloak cannot share an atomic transaction, production deployment needs a durable retry/outbox reconciliation worker.

Keycloak's standard Admin REST API supports logging out all sessions for a user. It does not expose a portable single-session logout operation, so that endpoint intentionally reports unsupported rather than accidentally logging out every session.