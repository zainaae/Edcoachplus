import uuid

from app.core.security import create_access_token, create_refresh_token, decode_token

from helpers import DEFAULT_PASSWORD, make_user


def _login(client, email, password=DEFAULT_PASSWORD):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def test_login_success_returns_tokens(client, db):
    user = make_user(db)
    resp = _login(client, user.email)
    assert resp.status_code == 200
    data = resp.json()
    assert data["access_token"]
    assert data["refresh_token"]
    assert data["token_type"] == "bearer"


def test_login_wrong_password(client, db):
    user = make_user(db)
    resp = _login(client, user.email, password="wrong-password")
    assert resp.status_code == 401


def test_login_unknown_email(client, db):
    resp = _login(client, f"nobody.{uuid.uuid4().hex}@example.com")
    assert resp.status_code == 401


def test_login_tokens_decode_with_correct_type(client, db):
    user = make_user(db, role="super_admin")
    data = _login(client, user.email).json()
    access = decode_token(data["access_token"])
    refresh = decode_token(data["refresh_token"])
    assert access["type"] == "access"
    assert access["role"] == "super_admin"
    assert access["school_id"] == user.school_id
    assert refresh["type"] == "refresh"


def test_me_with_valid_access_token(client, db):
    user = make_user(db)
    token = create_access_token(str(user.id), extra={"role": user.role, "school_id": user.school_id})
    resp = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["id"] == user.id
    assert data["email"] == user.email
    assert data["name"] == user.name
    assert data["role"] == user.role


def test_me_without_token(client):
    assert client.get("/api/auth/me").status_code == 401


def test_me_with_garbage_token(client):
    resp = client.get("/api/auth/me", headers={"Authorization": "Bearer not-a-real-token"})
    assert resp.status_code == 401


def test_me_with_refresh_token_rejected(client, db):
    user = make_user(db)
    token = create_refresh_token(str(user.id))
    resp = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 401


def test_inactive_user_login_forbidden(client, db):
    user = make_user(db, is_active=False)
    assert _login(client, user.email).status_code == 403


def test_inactive_user_me_blocked(client, db):
    user = make_user(db, is_active=False)
    token = create_access_token(str(user.id), extra={"role": user.role, "school_id": user.school_id})
    resp = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 401
