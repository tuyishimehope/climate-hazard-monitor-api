"""Dependencies for endpoints protected by a bearer access token.

Usage in any router:

    from app.api.v1.auth_tokens.dependencies import CurrentUser

    @router.get("/private")
    def private(user: CurrentUser) -> ...: ...
"""

from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.db.session import get_session
from app.model.models import User
from app.service.auth_tokens import service

LOGIN_URL = "/api/v1/auth_tokens/login"

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=LOGIN_URL)

DbSession = Annotated[Session, Depends(get_session)]
BearerToken = Annotated[str, Depends(oauth2_scheme)]


def unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status.HTTP_401_UNAUTHORIZED, detail, headers={"WWW-Authenticate": "Bearer"}
    )


def get_current_user(db: DbSession, token: BearerToken) -> User:
    try:
        user_id = service.user_id_from_access_token(token)
    except service.InvalidTokenError as exc:
        raise unauthorized("Could not validate credentials") from exc

    user = db.get(User, user_id)
    if user is None:  # deleted after the token was issued
        raise unauthorized("Could not validate credentials")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
