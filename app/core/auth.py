from typing import Annotated

import jwt
from fastapi import Cookie, Depends, Response
from fastapi.security.oauth2 import OAuth2PasswordBearer
from pydantic import ValidationError
from sqlmodel import select

from app.core.hasher import check_dummy_hash, check_password
from app.core.user import (
    get_user_by_id,
    get_user_by_name,
    is_user_an_administrator,
)
from app.db import Session, SessionDep
from app.lib.exceptions.http import AuthorizationError, ForbiddenError, NotFoundError
from app.models.auth import (
    AuthToken,
    AuthTokenResponse,
    RefreshToken,
    RefreshTokenTable,
)
from app.models.types.time import utc_now
from app.models.user import UserTable
from app.settings import settings

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/auth/login",
    refreshUrl="/auth/exchange",
    auto_error=False,
)
oauth2_scheme.make_not_authenticated_error = lambda: AuthorizationError()  # type: ignore


def encode_token(token: AuthToken) -> str:
    return jwt.encode(
        token.model_dump(mode="json"),
        key=settings.jwt_token,
        algorithm="HS256",
    )


def decode_token(token: str):
    return AuthToken.model_validate(
        jwt.decode(
            token,
            key=settings.jwt_token,
            algorithms=["HS256"],
        )
    )


async def _get_current_user(session: Session, token: str):
    try:
        auth_token = decode_token(token)
        user = await get_user_by_id(session, auth_token.sub)

        if not user:
            raise NotFoundError

        return user
    except ValidationError, jwt.PyJWTError, NotFoundError:
        raise AuthorizationError


async def get_current_user(
    session: SessionDep,
    token: str | None = Depends(oauth2_scheme),
):
    if not token:
        raise AuthorizationError
    return await _get_current_user(session, token)


async def get_current_optional_user(
    session: SessionDep,
    token: str | None = Depends(oauth2_scheme),
):
    return await _get_current_user(session, token) if token else None


CurrentUser = Annotated[UserTable, Depends(get_current_user)]
CurrentOptionalUser = Annotated[UserTable | None, Depends(get_current_optional_user)]


async def get_current_admin(user: CurrentUser):
    if not is_user_an_administrator(user):
        raise ForbiddenError
    return user


CurrentAdmin = Annotated[UserTable, Depends(get_current_admin)]


async def new_refresh_token_for(session: Session, user: UserTable):
    token = RefreshTokenTable(user=user)
    session.add(token)
    await session.commit()
    await session.refresh(token)

    return token


async def get_refresh_token_by_id(session: Session, id: str):
    token = await session.scalar(
        select(RefreshTokenTable).where(
            RefreshTokenTable.token == id,
        )
    )
    if token and token.expires_at <= utc_now():
        await session.delete(token)
        await session.commit()
        return None

    return token


async def exchange_refresh_token(session: Session, refresh_token: RefreshToken):
    token = await get_refresh_token_by_id(session, refresh_token.token)
    if not token or not token.user:
        raise AuthorizationError

    auth_token = AuthToken(sub=token.user.id, role=token.user.role)
    await session.delete(token)
    new_token = await new_refresh_token_for(session, token.user)
    return (AuthTokenResponse(access_token=encode_token(auth_token)), new_token)


def send_refresh_token(token: RefreshTokenTable, response: Response):
    response.set_cookie(
        key="refresh_token",
        value=token.token,
        expires=token.expires_at,
        domain=settings.cookie_domain,
        httponly=True,
        samesite="none",
        secure=True,
        partitioned=True,
    )


def delete_refresh_token(response: Response):
    response.delete_cookie(key="refresh_token")


async def get_refresh_token(session: SessionDep, refresh_token: str = Cookie()):
    tok = await get_refresh_token_by_id(session, refresh_token)
    if not tok:
        raise AuthorizationError
    return RefreshToken.model_validate(tok)


RefreshTokenDep = Annotated[RefreshToken, Depends(get_refresh_token)]


async def _login_inner(session: Session, username: str, password: str):
    try:
        user = await get_user_by_name(session, username)
        if not user:
            check_dummy_hash()
            raise NotFoundError

        if user.password and check_password(user.password, password):
            return user

        raise NotFoundError

    except NotFoundError:
        raise AuthorizationError


async def login(session: Session, username: str, password: str, response: Response):
    user = await _login_inner(session, username, password)
    refresh_token = await new_refresh_token_for(session, user)
    auth_token = AuthToken(sub=user.id, role=user.role)
    send_refresh_token(refresh_token, response)
    return AuthTokenResponse(access_token=encode_token(auth_token))
