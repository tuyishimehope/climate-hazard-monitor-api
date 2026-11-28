from datetime import UTC, datetime, timedelta

import pytest

from app.service.auth.schema import SignupRequest
from app.service.auth.service import signup
from app.service.auth_tokens.service import create_access_token

EMAIL = "Amina@Example.com"
PASSWORD = "correct-horse-battery"
BASE = "/api/v1/auth_tokens"


@pytest.fixture
def user(session):
    data = SignupRequest(email=EMAIL, password=PASSWORD, confirm_password=PASSWORD)
    return signup(session, data)


def login(client, email=EMAIL, password=PASSWORD):
    return client.post(f"{BASE}/login", data={"username": email, "password": password})


def me(client, access_token):
    return client.get(f"{BASE}/me", headers={"Authorization": f"Bearer {access_token}"})


def refresh(client, refresh_token):
    return client.post(f"{BASE}/refresh", json={"refresh_token": refresh_token})


def test_login_returns_token_pair_and_me_hides_password_hash(client, user):
    response = login(client, email=EMAIL.upper())  # emails are case-insensitive

    assert response.status_code == 200
    tokens = response.json()
    assert tokens["token_type"] == "bearer"
    assert tokens["expires_in"] > 0

    profile = me(client, tokens["access_token"])
    assert profile.status_code == 200
    assert profile.json()["email"] == EMAIL.lower()
    assert "password_hash" not in profile.json()


@pytest.mark.parametrize(
    ("email", "password"), [(EMAIL, "wrong-password"), ("nobody@example.com", PASSWORD)]
)
def test_login_rejects_bad_credentials(client, user, email, password):
    response = login(client, email, password)

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_refresh_rotates_tokens(client, user):
    first = login(client).json()

    second = refresh(client, first["refresh_token"])

    assert second.status_code == 200
    assert second.json()["refresh_token"] != first["refresh_token"]
    assert me(client, second.json()["access_token"]).status_code == 200


def test_reusing_a_refresh_token_revokes_the_whole_login(client, user):
    first = login(client).json()
    second = refresh(client, first["refresh_token"]).json()

    reused = refresh(client, first["refresh_token"])

    assert reused.status_code == 401
    assert refresh(client, second["refresh_token"]).status_code == 401


def test_logout_revokes_the_refresh_token(client, user):
    tokens = login(client).json()

    response = client.post(
        f"{BASE}/logout", json={"refresh_token": tokens["refresh_token"]}
    )

    assert response.status_code == 204
    assert refresh(client, tokens["refresh_token"]).status_code == 401


def test_refresh_token_is_not_an_access_token(client, user):
    tokens = login(client).json()

    assert me(client, tokens["refresh_token"]).status_code == 401


def test_me_rejects_expired_and_tampered_tokens(client, user):
    an_hour_ago = datetime.now(UTC) - timedelta(hours=1)
    expired = create_access_token(user.id, an_hour_ago)
    valid = login(client).json()["access_token"]
    tampered = valid[:-4] + ("AAAA" if not valid.endswith("AAAA") else "BBBB")

    assert me(client, expired).status_code == 401
    assert me(client, tampered).status_code == 401
    assert me(client, "not-a-jwt").status_code == 401
