from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm

from app.api.v1.auth_tokens.dependencies import CurrentUser, DbSession, unauthorized
from app.model.models import User
from app.service.auth.schema import UserResponse
from app.service.auth.service import InvalidCredentialsError
from app.service.auth_tokens import service
from app.service.auth_tokens.schema import RefreshRequest, TokenPair

AUTH_TOKENS_ROUTER = APIRouter(prefix="/api/v1/auth_tokens", tags=["auth_tokens"])

LoginForm = Annotated[OAuth2PasswordRequestForm, Depends()]


@AUTH_TOKENS_ROUTER.post("/login")
def login(form: LoginForm, db: DbSession) -> TokenPair:
    """OAuth2 password flow. Send the email in the `username` field."""
    try:
        return service.login(db, form.username, form.password)
    except InvalidCredentialsError as exc:
        raise unauthorized("Invalid email or password") from exc


@AUTH_TOKENS_ROUTER.post("/refresh")
def refresh(data: RefreshRequest, db: DbSession) -> TokenPair:
    """Swap a refresh token for a new pair. Each refresh token works once."""
    try:
        return service.refresh(db, data.refresh_token)
    except service.InvalidTokenError as exc:
        raise unauthorized("Invalid refresh token") from exc


@AUTH_TOKENS_ROUTER.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(data: RefreshRequest, db: DbSession) -> None:
    """Revoke the refresh token. The access token expires on its own."""
    service.logout(db, data.refresh_token)


@AUTH_TOKENS_ROUTER.get("/me", response_model=UserResponse)
def me(user: CurrentUser) -> User:
    return user
