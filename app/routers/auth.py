from fastapi import APIRouter, Depends, Response
from fastapi.security.oauth2 import OAuth2PasswordRequestFormStrict

from app.api.auth import (
    CurrentUser,
    RefreshTokenDep,
    exchange_refresh_token,
    send_refresh_token,
)
from app.api.auth import login as login_user
from app.api.user import register_user, user_delete_self
from app.db import SessionDep
from app.lib.exceptions.http import AuthorizationError, ConflictError
from app.lib.responses import responses
from app.models.auth import AuthTokenResponse
from app.models.user import RegisterUserRequest, User

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", responses=responses(ConflictError), status_code=201)
async def register(session: SessionDep, req: RegisterUserRequest) -> User:
    user = await register_user(session, req)
    return User.model_validate(user)


@router.post("/login", responses=responses(AuthorizationError), status_code=200)
async def login(
    session: SessionDep,
    response: Response,
    req: OAuth2PasswordRequestFormStrict = Depends(),
) -> AuthTokenResponse:
    return await login_user(session, req.username, req.password, response)


@router.post("/refresh", responses=responses(AuthorizationError), status_code=200)
async def refresh(
    session: SessionDep,
    refresh_token: RefreshTokenDep,
    response: Response,
) -> AuthTokenResponse:
    auth_token, new_refresh_token, expires_at = await exchange_refresh_token(
        session,
        refresh_token,
    )
    send_refresh_token(new_refresh_token, expires_at, response)
    return auth_token


@router.get("/me", responses=responses(AuthorizationError), status_code=200)
async def get_me(user: CurrentUser) -> User:
    return User.model_validate(user)


@router.delete("/me", responses=responses(AuthorizationError), status_code=204)
async def delete_me(session: SessionDep, user: CurrentUser):
    await user_delete_self(session, user)
