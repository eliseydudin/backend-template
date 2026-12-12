import secrets
from datetime import timedelta
from typing import Annotated, Literal

from pydantic import PlainSerializer
from sqlmodel import Field, Relationship

from app.lib.snowflake import SnowflakeId
from app.models.base import Base, PrimaryKeyBase
from app.models.types.time import (
    IntTimestamp,
    Timestamp,
    UtcDefault,
    utc_now,
)
from app.models.user import UserRole, UserTable

SnowflakeIdStr = Annotated[SnowflakeId, PlainSerializer(str)]


class AuthToken(Base):
    sub: SnowflakeIdStr
    role: UserRole
    iat: IntTimestamp = UtcDefault()
    exp: IntTimestamp = UtcDefault(delay=timedelta(minutes=30))


class AuthTokenResponse(Base):
    model_config = {"alias_generator": None}  # noqa: RUF012 # ty: ignore[invalid-assignment]

    access_token: str
    token_type: Literal["bearer"] = "bearer"


class RefreshToken(Base):
    token: str = Field(default_factory=lambda: secrets.token_urlsafe(16), unique=True)


class RefreshTokenTable(PrimaryKeyBase, table=True):
    token_hash: bytes = Field(unique=True)
    expires_at: Timestamp = Field(
        default_factory=lambda: utc_now() + timedelta(days=14)
    )
    user_id: int | None = Field(default=None, foreign_key="user.primary_key")
    user: UserTable | None = Relationship(
        sa_relationship_kwargs={"lazy": "selectin"},
    )


class RefreshTokenResponse(RefreshToken):
    expires_at: Timestamp
