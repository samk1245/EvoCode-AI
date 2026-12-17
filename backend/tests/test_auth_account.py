"""Tests for password reset, password change, and account deletion flows."""
from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app.db.seed import seed_demo_runs, seed_platform_defaults
from backend.app.db.session import get_db, init_db
from backend.app.main import app
from backend.app.models.platform import PasswordResetToken


@pytest.fixture()
def test_env(tmp_path):
    db_file = tmp_path / "test_auth_account.db"
    test_engine = create_engine(
        f"sqlite:///{db_file}", connect_args={"check_same_thread": False}
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    init_db(test_engine)

    db = TestingSessionLocal()
    seed_demo_runs(db)
    seed_platform_defaults(db)
    db.close()

    def override_get_db():
        s = TestingSessionLocal()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client, TestingSessionLocal
    app.dependency_overrides.clear()


def _register(client: TestClient, email: str, username: str, password: str = "StrongPassword123!"):
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "username": username,
            "full_name": f"{username} User",
            "password": password,
        },
    )
    assert res.status_code == 201, res.text
    return res.json()


def test_password_reset_flow(test_env):
    client, SessionLocal = test_env
    _register(client, "reset@test.dev", "reset_user", "InitialPass123!")

    # Unknown email returns generic 200 without leaking a token
    unknown_res = client.post(
        "/api/v1/auth/password-reset/request",
        json={"email": "nobody@test.dev"},
    )
    assert unknown_res.status_code == 200
    assert "reset_token" not in unknown_res.json()

    # Valid email generates a reset token
    req_res = client.post(
        "/api/v1/auth/password-reset/request",
        json={"email": "reset@test.dev"},
    )
    assert req_res.status_code == 200
    token = req_res.json()["reset_token"]
    assert token

    # Wrong token fails
    bad_confirm = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={
            "email": "reset@test.dev",
            "reset_token": "wrong-token-value",
            "new_password": "NewPassword456!",
        },
    )
    assert bad_confirm.status_code == 400

    # Valid token resets password
    ok_confirm = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={
            "email": "reset@test.dev",
            "reset_token": token,
            "new_password": "NewPassword456!",
        },
    )
    assert ok_confirm.status_code == 200

    # Token cannot be reused
    reuse_confirm = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={
            "email": "reset@test.dev",
            "reset_token": token,
            "new_password": "AnotherPassword789!",
        },
    )
    assert reuse_confirm.status_code == 400

    # Old password fails, new password succeeds
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email_or_username": "reset@test.dev", "password": "InitialPass123!"},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email_or_username": "reset@test.dev", "password": "NewPassword456!"},
        ).status_code
        == 200
    )

    # Expired token is rejected
    req_res2 = client.post(
        "/api/v1/auth/password-reset/request",
        json={"email": "reset@test.dev"},
    )
    expired_token = req_res2.json()["reset_token"]
    with SessionLocal() as db:
        row = db.query(PasswordResetToken).filter(PasswordResetToken.used.is_(False)).first()
        row.expires_at = datetime.now(timezone.utc) - timedelta(minutes=5)
        db.commit()

    expired_res = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={
            "email": "reset@test.dev",
            "reset_token": expired_token,
            "new_password": "ExpiredTryPassword123!",
        },
    )
    assert expired_res.status_code == 400


def test_change_password_and_delete_account(test_env):
    client, _ = test_env
    auth = _register(client, "alice_acc@test.dev", "alice_acc", "InitialPass123!")
    headers = {"Authorization": f"Bearer {auth['access_token']}"}

    # Create owned resources to verify clean cascade/cleanup on deletion
    ws_res = client.post(
        "/api/v1/workspaces",
        headers=headers,
        json={"name": "Alice Temp WS", "description": "Temp workspace"},
    )
    assert ws_res.status_code == 201

    proj_res = client.post(
        "/api/v1/projects/generate",
        headers=headers,
        json={
            "name": "Alice Temp API",
            "description": "Temp project",
            "project_type": "backend",
            "language": "python",
            "framework": "fastapi",
        },
    )
    assert proj_res.status_code == 201

    # Wrong current password rejected
    bad_change = client.post(
        "/api/v1/auth/change-password",
        headers=headers,
        json={"current_password": "WrongPassword!", "new_password": "UpdatedPass456!"},
    )
    assert bad_change.status_code == 400

    # Valid password change succeeds
    ok_change = client.post(
        "/api/v1/auth/change-password",
        headers=headers,
        json={"current_password": "InitialPass123!", "new_password": "UpdatedPass456!"},
    )
    assert ok_change.status_code == 200

    # Wrong password rejected for account deletion
    bad_del = client.request(
        "DELETE",
        "/api/v1/auth/me",
        headers=headers,
        json={"password": "InitialPass123!"},
    )
    assert bad_del.status_code == 401

    # Correct password deletes account cleanly
    ok_del = client.request(
        "DELETE",
        "/api/v1/auth/me",
        headers=headers,
        json={"password": "UpdatedPass456!"},
    )
    assert ok_del.status_code == 200

    # Subsequent login and /auth/me fail
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email_or_username": "alice_acc@test.dev", "password": "UpdatedPass456!"},
        ).status_code
        == 401
    )
