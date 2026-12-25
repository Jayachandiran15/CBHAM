import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_current_user, require_roles
from app.core.rate_limit import auth_rate_limiter
from app.db.init_db import seed_reference_data
from app.db.session import get_db
from app.main import app
from app.models import AuditLog, Base


@pytest.fixture()
def auth_client():
    auth_rate_limiter.reset()
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    TestingSessionLocal = sessionmaker(
        autocommit=False, autoflush=False, bind=engine, expire_on_commit=False
    )
    Base.metadata.create_all(engine)

    with TestingSessionLocal() as seed_db:
        seed_reference_data(seed_db)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client, TestingSessionLocal
    app.dependency_overrides.clear()


def test_register_login_refresh_and_me(auth_client):
    client, SessionMaker = auth_client

    reg_res = client.post(
        "/api/v1/auth/register",
        json={
            "email": "ada@cbham.ai",
            "full_name": "Ada Lovelace",
            "password": "StrongPassword!2026",
        },
    )
    assert reg_res.status_code == 201
    reg_data = reg_res.json()
    assert reg_data["user"]["email"] == "ada@cbham.ai"
    assert reg_data["user"]["role"] == "researcher"
    assert "access_token" in reg_data
    assert "refresh_token" in reg_data

    # Duplicate email returns 409
    dup_res = client.post(
        "/api/v1/auth/register",
        json={
            "email": "ada@cbham.ai",
            "full_name": "Ada Duplicate",
            "password": "StrongPassword!2026",
        },
    )
    assert dup_res.status_code == 409

    # /auth/me requires Bearer token
    unauth = client.get("/api/v1/auth/me")
    assert unauth.status_code == 401

    me_res = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {reg_data['access_token']}"},
    )
    assert me_res.status_code == 200
    assert me_res.json()["full_name"] == "Ada Lovelace"

    # Bad login fails with 401
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "ada@cbham.ai", "password": "WrongPassword"},
    )
    assert bad_login.status_code == 401

    # Valid login works
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "ada@cbham.ai", "password": "StrongPassword!2026"},
    )
    assert login_res.status_code == 200
    tokens = login_res.json()

    # Refresh token issues new tokens
    refresh_res = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert refresh_res.status_code == 200
    assert refresh_res.json()["access_token"]

    # Access token rejected as refresh token
    bad_refresh = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["access_token"]},
    )
    assert bad_refresh.status_code == 401

    # Profile update persists
    patch_res = client.patch(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
        json={"full_name": "Ada Byron", "preferences": {"default_trials": 5}},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["full_name"] == "Ada Byron"
    assert patch_res.json()["preferences"]["default_trials"] == 5

    # Audit logs recorded
    with SessionMaker() as db:
        actions = [row.action for row in db.query(AuditLog).all()]
        assert "auth.register" in actions
        assert "auth.login" in actions
        assert "auth.login_failed" in actions
        assert "auth.refresh" in actions


def test_forgot_and_reset_password_and_rbac(auth_client):
    client, _ = auth_client

    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "grace@cbham.ai",
            "full_name": "Grace Hopper",
            "password": "InitialPassword!1",
        },
    ).json()

    # Forgot password returns preview token in development mode
    forgot_res = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "grace@cbham.ai"},
    )
    assert forgot_res.status_code == 200
    reset_token = forgot_res.json()["reset_token_preview"]
    assert reset_token

    # Reset password works
    reset_res = client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_token, "new_password": "UpdatedPassword!2"},
    )
    assert reset_res.status_code == 200

    # Old password fails, new password succeeds
    old_login = client.post(
        "/api/v1/auth/login",
        json={"email": "grace@cbham.ai", "password": "InitialPassword!1"},
    )
    assert old_login.status_code == 401

    new_login = client.post(
        "/api/v1/auth/login",
        json={"email": "grace@cbham.ai", "password": "UpdatedPassword!2"},
    )
    assert new_login.status_code == 200

    # RBAC dependency check: researcher denied admin-only route
    from fastapi import Depends

    @app.get("/api/v1/_test_admin_only")
    def _admin_only(_=Depends(require_roles("admin"))):
        return {"ok": True}

    @app.get("/api/v1/_test_researcher_ok")
    def _researcher_ok(user=Depends(require_roles("researcher", "admin"))):
        return {"user": user.email}

    token = new_login.json()["access_token"]
    denied = client.get(
        "/api/v1/_test_admin_only",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert denied.status_code == 403

    allowed = client.get(
        "/api/v1/_test_researcher_ok",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert allowed.status_code == 200
    assert allowed.json()["user"] == "grace@cbham.ai"


def test_production_settings_reject_unsafe_defaults():
    from pydantic import ValidationError

    from app.core.config import Settings

    with pytest.raises(ValidationError, match="JWT_SECRET_KEY"):
        Settings(
            _env_file=None,
            APP_ENV="production",
            DEBUG=False,
            JWT_SECRET_KEY="short-secret",
        )

    with pytest.raises(ValidationError, match="DEBUG must be false"):
        Settings(
            _env_file=None,
            APP_ENV="production",
            DEBUG=True,
            JWT_SECRET_KEY="a" * 64,
        )

    with pytest.raises(ValidationError, match="Wildcard CORS"):
        Settings(
            _env_file=None,
            APP_ENV="production",
            DEBUG=False,
            JWT_SECRET_KEY="a" * 64,
            CORS_ORIGINS="*",
        )

    safe = Settings(
        _env_file=None,
        APP_ENV="production",
        DEBUG=False,
        JWT_SECRET_KEY="a" * 64,
        CORS_ORIGINS="https://cbham.example",
    )
    assert safe.cors_origin_list == ["https://cbham.example"]


def test_access_token_extra_claims_cannot_override_reserved_claims():
    import jwt

    from app.core.config import settings
    from app.core.security import create_access_token, decode_token

    token = create_access_token(
        subject="user-123",
        role="researcher",
        extra_claims={"tenant": "research"},
    )
    payload = decode_token(token)
    assert payload["sub"] == "user-123"
    assert payload["role"] == "researcher"
    assert payload["type"] == "access"
    assert payload["tenant"] == "research"

    for reserved in ("sub", "role", "type", "iat", "exp", "jti"):
        with pytest.raises(ValueError, match="reserved JWT claims"):
            create_access_token(
                subject="user-123",
                role="researcher",
                extra_claims={reserved: "attacker-controlled"},
            )
