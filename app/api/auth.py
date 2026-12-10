from datetime import timedelta
from hashlib import sha256
from typing import Annotated

import jwt
from fastapi import Cookie, Depends, Response
from fastapi.security.oauth2 import OAuth2PasswordBearer
from pydantic import ValidationError
from sqlmodel import select

from app.api.hasher import check_dummy_hash, check_password
from app.api.user import (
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
    RefreshTokenResponse,
    RefreshTokenTable,
)
from app.models.types.time import utc_now
from app.models.user import UserTable
from app.settings import settings

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/auth/login",
    refreshUrl="/auth/refresh",
    auto_error=False,
)
oauth2_scheme.make_not_authenticated_error = lambda: AuthorizationError()  # type: ignore
encoded_refresh_token = settings.refresh_token_secret.encode()


def encode_token(token: AuthToken) -> str:
    return jwt.encode(
        token.model_dump(mode="json"),
        key=settings.access_token_secret,
        algorithm="HS256",
    )


def decode_token(token: str):
    return AuthToken.model_validate(
        jwt.decode(
            token,
            key=settings.access_token_secret,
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

# Refresh tokens


def encode_public_refresh_token(token: RefreshToken):
    hash = sha256(encoded_refresh_token)
    hash.update(token.token.encode())
    return hash.digest()


async def get_refresh_token_in_database(session: Session, public_token: RefreshToken):
    to_search_for = encode_public_refresh_token(public_token)
    query = select(RefreshTokenTable).where(
        RefreshTokenTable.token_hash == to_search_for
    )
    token = await session.scalar(query)

    if token and token.expires_at <= utc_now():
        await session.delete(token)
        await session.commit()
        return None

    return token


async def exchange_refresh_token(session: Session, token: RefreshTokenTable):
    if not token.user:
        raise AuthorizationError

    refresh_tok = RefreshToken()
    token.token_hash = encode_public_refresh_token(refresh_tok)
    token.expires_at = utc_now() + timedelta(days=14)
    session.add(token)
    await session.commit()

    auth_token = AuthToken(sub=token.user.id, role=token.user.role)

    return (
        AuthTokenResponse(access_token=encode_token(auth_token)),
        RefreshTokenResponse(token=refresh_tok.token, expires_at=token.expires_at),
    )


async def add_token_to_table(session: Session, user: UserTable, token: RefreshToken):
    token_table = RefreshTokenTable(
        token_hash=encode_public_refresh_token(token),
        user=user,
    )
    session.add(token_table)
    return token_table


def send_refresh_token(
    resp: RefreshTokenResponse,
    response: Response,
):
    response.set_cookie(
        key="refresh_token",
        value=resp.token,
        expires=resp.expires_at,
        domain=settings.cookie_domain,
        httponly=True,
        samesite="none",
        secure=True,
        partitioned=True,
    )


def delete_refresh_token(response: Response):
    response.delete_cookie(key="refresh_token")


async def get_refresh_token(session: SessionDep, refresh_token: str = Cookie()):
    tok = await get_refresh_token_in_database(
        session,
        RefreshToken(token=refresh_token),
    )
    if not tok:
        raise AuthorizationError
    return tok


RefreshTokenDep = Annotated[RefreshTokenTable, Depends(get_refresh_token)]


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
    auth_token = AuthToken(sub=user.id, role=user.role)

    token = RefreshToken()
    refresh_token = await add_token_to_table(session, user, token)
    await session.commit()
    send_refresh_token(
        RefreshTokenResponse(token=token.token, expires_at=refresh_token.expires_at),
        response,
    )

    return AuthTokenResponse(access_token=encode_token(auth_token))
