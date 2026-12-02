from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import FastAPI, HTTPException, Request
from fastapi.testclient import TestClient

import command_descriptions.security as security


ISSUER = "https://identity.example/realms/food-delivery"
AUDIENCE = "food-delivery-command-descriptions-api"


@pytest.fixture
def signing_keys():
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return private_key, private_key.public_key()


def token(private_key, *, issuer=ISSUER, audience=AUDIENCE, expires_in=300):
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "iss": issuer,
            "aud": audience,
            "sub": "keycloak-user-123",
            "iat": now,
            "exp": now + timedelta(seconds=expires_in),
            "client_id": "42",
            "realm_access": {"roles": ["client"]},
        },
        private_key,
        algorithm="RS256",
        headers={"kid": "test-key"},
    )


def test_missing_bearer_token_is_rejected(monkeypatch, signing_keys):
    private_key, public_key = signing_keys
    monkeypatch.setenv("KEYCLOAK_ISSUER", ISSUER)
    monkeypatch.setenv("KEYCLOAK_AUDIENCE", AUDIENCE)
    monkeypatch.setattr(
        security,
        "_jwks_client",
        lambda _: SimpleNamespace(get_signing_key_from_jwt=lambda _: SimpleNamespace(key=public_key)),
    )
    app = FastAPI()
    app.add_middleware(security.KeycloakAuthMiddleware)

    @app.get("/protected")
    def protected():
        return {"ok": True}

    assert TestClient(app).get("/protected").status_code == 401


def test_valid_access_token_is_accepted(monkeypatch, signing_keys):
    private_key, public_key = signing_keys
    monkeypatch.setenv("KEYCLOAK_ISSUER", ISSUER)
    monkeypatch.setenv("KEYCLOAK_AUDIENCE", AUDIENCE)
    monkeypatch.setattr(
        security,
        "_jwks_client",
        lambda _: SimpleNamespace(get_signing_key_from_jwt=lambda _: SimpleNamespace(key=public_key)),
    )
    app = FastAPI()
    app.add_middleware(security.KeycloakAuthMiddleware)

    @app.get("/protected")
    def protected(request: Request):
        return {"subject": request.state.principal["sub"]}

    response = TestClient(app).get(
        "/protected",
        headers={"Authorization": f"Bearer {token(private_key)}"},
    )
    assert response.status_code == 200
    assert response.json()["subject"] == "keycloak-user-123"


@pytest.mark.parametrize(
    "claims",
    [
        {"issuer": "https://attacker.example/realms/other"},
        {"audience": "another-api"},
        {"expires_in": -60},
    ],
)
def test_wrong_issuer_audience_or_expiration_is_rejected(monkeypatch, signing_keys, claims):
    private_key, public_key = signing_keys
    monkeypatch.setenv("KEYCLOAK_ISSUER", ISSUER)
    monkeypatch.setenv("KEYCLOAK_AUDIENCE", AUDIENCE)
    monkeypatch.setattr(
        security,
        "_jwks_client",
        lambda _: SimpleNamespace(get_signing_key_from_jwt=lambda _: SimpleNamespace(key=public_key)),
    )
    app = FastAPI()
    app.add_middleware(security.KeycloakAuthMiddleware)

    @app.get("/protected")
    def protected():
        return {"ok": True}

    signed = token(
        private_key,
        issuer=claims.get("issuer", ISSUER),
        audience=claims.get("audience", AUDIENCE),
        expires_in=claims.get("expires_in", 300),
    )
    response = TestClient(app).get("/protected", headers={"Authorization": f"Bearer {signed}"})
    assert response.status_code == 401


def test_resource_ownership_and_admin_override():
    request = Request({"type": "http", "headers": []})
    request.state.principal = {"client_id": "42"}
    request.state.roles = ("client",)
    security.require_resource_owner(request, "client_id", 42)
    with pytest.raises(HTTPException) as error:
        security.require_resource_owner(request, "client_id", 99)
    assert error.value.status_code == 403

    request.state.roles = ("admin",)
    security.require_role(request, "owner")
    security.require_resource_owner(request, "owner_id", 99)
