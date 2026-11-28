"""Token authentication: JWT access tokens plus rotating refresh tokens.

- Access tokens are short-lived JWTs. They are checked without a database
  lookup and can't be revoked, which is why they expire quickly.
- Refresh tokens are random strings stored (hashed) in the database. Each one
  works once: using it returns a new pair and revokes the old token. If a
  revoked token is used again, someone has a copy, so every refresh token of
  that user is revoked.
"""

import secrets
from datetime import UTC, datetime, timedelta

import jwt
from sqlalchemy.orm import Session

from app.core.config import settings
from app.service.auth.service import authenticate, hash_token
from app.service.auth_tokens import crud
from app.service.auth_tokens.schema import TokenPair

ALGORITHM = "HS256"
ISSUER = "climate-hazard-monitor-api"  # also used as the audience
ACCESS_TOKEN_TYPE = "access"  # noqa: S105 (claim value, not a secret)
ACCESS_TOKEN_TTL = timedelta(minutes=settings.ACCESS_TOKEN_TTL_MINUTES)
REFRESH_TOKEN_TTL = timedelta(days=settings.REFRESH_TOKEN_TTL_DAYS)


class InvalidTokenError(Exception):
    """The token is malformed, forged, expired or revoked."""


def login(db: Session, email: str, password: str) -> TokenPair:
    """Raises InvalidCredentialsError if the email or password is wrong."""
    user = authenticate(db, email, password)
    return _issue_tokens(db, user.id)


def refresh(db: Session, refresh_token: str) -> TokenPair:
    """Exchange a refresh token for a new pair. The old token stops working."""
    now = datetime.now(UTC)
    stored = crud.get_unexpired(db, hash_token(refresh_token), now)
    if stored is None:
        raise InvalidTokenError

    if not crud.revoke(db, stored.id, now):
        crud.revoke_all_for_user(db, stored.user_id, now)
        db.commit()
        raise InvalidTokenError

    return _issue_tokens(db, stored.user_id)


def logout(db: Session, refresh_token: str) -> None:
    now = datetime.now(UTC)
    stored = crud.get_unexpired(db, hash_token(refresh_token), now)
    if stored is not None:
        crud.revoke(db, stored.id, now)
        db.commit()


def create_access_token(user_id: int, now: datetime) -> str:
    claims = {
        "sub": str(user_id),
        "type": ACCESS_TOKEN_TYPE,
        "iss": ISSUER,
        "aud": ISSUER,
        "iat": now,
        "exp": now + ACCESS_TOKEN_TTL,
        "jti": secrets.token_urlsafe(16),
    }
    return jwt.encode(claims, _signing_key(), algorithm=ALGORITHM)


def user_id_from_access_token(token: str) -> int:
    """Validate an access token and return the user id it was issued to."""
    try:
        claims = jwt.decode(
            token,
            _signing_key(),
            algorithms=[ALGORITHM],
            audience=ISSUER,
            issuer=ISSUER,
            options={"require": ["exp", "iat", "sub"]},
        )
    except jwt.InvalidTokenError as exc:
        raise InvalidTokenError from exc

    if claims.get("type") != ACCESS_TOKEN_TYPE:
        raise InvalidTokenError
    return int(claims["sub"])


def _issue_tokens(db: Session, user_id: int) -> TokenPair:
    now = datetime.now(UTC)
    refresh_token = secrets.token_urlsafe(32)
    crud.add(
        db,
        user_id=user_id,
        token_hash=hash_token(refresh_token),
        expires_at=now + REFRESH_TOKEN_TTL,
    )
    db.commit()
    return TokenPair(
        access_token=create_access_token(user_id, now),
        refresh_token=refresh_token,
        expires_in=int(ACCESS_TOKEN_TTL.total_seconds()),
    )


def _signing_key() -> str:
    return settings.SECRET_KEY.get_secret_value()
