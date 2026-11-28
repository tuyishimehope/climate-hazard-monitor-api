"""Refresh token queries.

These functions don't commit: the service commits once per operation, so a
rotation (revoke old + store new) is saved together or not at all.
"""

from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.model.models import RefreshToken


def add(db: Session, *, user_id: int, token_hash: str, expires_at: datetime) -> None:
    db.add(RefreshToken(user_id=user_id, token_hash=token_hash, expires_at=expires_at))


def get_unexpired(db: Session, token_hash: str, now: datetime) -> RefreshToken | None:
    """Find a token that hasn't expired yet, whether or not it was revoked."""
    return db.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash == token_hash,
            RefreshToken.expires_at > now,
        )
    )


def revoke(db: Session, token_id: int, now: datetime) -> bool:
    """Revoke one token. Returns False if it was already revoked.

    The check and the update are one statement, so two concurrent requests
    can't both use the same refresh token.
    """
    revoked_id = db.scalar(
        update(RefreshToken)
        .where(RefreshToken.id == token_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=now)
        .returning(RefreshToken.id)
    )
    return revoked_id is not None


def revoke_all_for_user(db: Session, user_id: int, now: datetime) -> None:
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=now)
    )
