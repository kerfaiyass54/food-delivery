"""Fail-closed Keycloak JWT authentication for this FastAPI service.

Required environment:
  KEYCLOAK_ISSUER=https://identity.example/realms/food-delivery
  KEYCLOAK_AUDIENCE=<the audience configured for this service>
Optional:
  KEYCLOAK_JWKS_URL=<issuer>/protocol/openid-connect/certs
"""
import os
from functools import lru_cache

import jwt
from fastapi import Request
from fastapi.responses import JSONResponse
from jwt import InvalidTokenError, PyJWKClient
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.concurrency import run_in_threadpool


@lru_cache(maxsize=8)
def _jwks_client(url: str) -> PyJWKClient:
    return PyJWKClient(url, cache_keys=True, lifespan=300)


class KeycloakAuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        path = request.url.path.rstrip("/")
        public_suffixes = ("/health", "/health/live", "/health/ready", "/openapi.json", "/docs", "/redoc")
        if request.method == "OPTIONS" or any(path.endswith(suffix) for suffix in public_suffixes):
            return await call_next(request)

        issuer = os.getenv("KEYCLOAK_ISSUER", "").rstrip("/")
        audience = os.getenv("KEYCLOAK_AUDIENCE", "")
        environment = (os.getenv("APP_ENV") or os.getenv("ENVIRONMENT") or "development").lower()
        if not issuer or not audience:
            return JSONResponse(status_code=503, content={"detail": "Authentication is not configured."})
        if environment in {"prod", "production"} and not issuer.startswith("https://"):
            return JSONResponse(status_code=503, content={"detail": "Production identity endpoints must use HTTPS."})

        authorization = request.headers.get("Authorization", "")
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() != "bearer" or not token.strip():
            return JSONResponse(status_code=401, content={"detail": "Bearer token required."},
                                headers={"WWW-Authenticate": "Bearer"})

        jwks_url = os.getenv("KEYCLOAK_JWKS_URL") or f"{issuer}/protocol/openid-connect/certs"
        if environment in {"prod", "production"} and not jwks_url.startswith("https://"):
            return JSONResponse(status_code=503, content={"detail": "Production JWKS endpoints must use HTTPS."})
        try:
            signing_key = await run_in_threadpool(_jwks_client(jwks_url).get_signing_key_from_jwt, token)
            claims = jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256"],
                issuer=issuer,
                audience=audience,
                leeway=30,
                options={"require": ["exp", "iss", "aud", "sub"]},
            )
        except (InvalidTokenError, ValueError):
            return JSONResponse(status_code=401, content={"detail": "Invalid or expired access token."},
                                headers={"WWW-Authenticate": "Bearer"})
        except Exception:
            return JSONResponse(status_code=503, content={"detail": "Identity provider keys are unavailable."})

        request.state.principal = claims
        request.state.roles = tuple(claims.get("realm_access", {}).get("roles", []))
        return await call_next(request)


def require_role(request: Request, *allowed_roles: str) -> None:
    roles = set(getattr(request.state, "roles", ()))
    if "admin" in roles:
        return
    if not roles.intersection(allowed_roles):
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="Insufficient role.")


def require_resource_owner(request: Request, claim_name: str, resource_id: int) -> None:
    """Compare a route/body resource ID with a signed Keycloak user-attribute claim."""
    from fastapi import HTTPException
    principal = getattr(request.state, "principal", {})
    value = principal.get(claim_name)
    try:
        permitted = value is not None and int(value) == int(resource_id)
    except (TypeError, ValueError):
        permitted = False
    if not permitted and "admin" not in set(getattr(request.state, "roles", ())):
        raise HTTPException(status_code=403, detail="You cannot access this resource.")
