from enum import auto

from pydantic import field_validator, model_validator
from sqlmodel import Field

from app.lib.snowflake import SnowflakeIdRequireStr
from app.models.base import (
    Base,
    PrimaryKeyBase,
    SnowflakeIdBase,
)
from app.models.types.normalized_string import NormalizedStr
from app.models.types.pascal_case_enum import PascalCaseEnum
from app.models.types.time import CreatedAt, Timestamp, UpdatedAt

USERNAME_REGEX = r"^[a-zA-Z0-9._]*$"
PASSWORD_REGEX = r"^[a-zA-Z0-9._?/+-]*$"


class UserRole(PascalCaseEnum):
    USER = auto()
    ADMIN = auto()
    SUPERUSER = auto()


class UserBase(Base):
    username: NormalizedStr = Field(
        min_length=1,
        max_length=32,
        unique=True,
        regex=USERNAME_REGEX,
    )

    @field_validator("username", mode="before")
    @classmethod
    def validate_username(cls, username: str):
        if username[0].isdigit():
            raise ValueError("Usernames can't start with a digit")

        for special_symbol in [".", "_"]:
            if username[0] == special_symbol:
                raise ValueError(
                    f"Username can't start with the special symbol '{special_symbol}'"
                )

            if username[-1] == special_symbol:
                raise ValueError(
                    f"Username can't end with the special symbol '{special_symbol}'"
                )

            if (special_symbol * 2) in username:
                raise ValueError(
                    f"Can't have 2 special symbols '{special_symbol}' next to eachother"
                )

        return username


class UserExtraBase(UserBase, SnowflakeIdBase):
    role: UserRole = Field(default=UserRole.USER)
    created_at: Timestamp = CreatedAt()
    updated_at: Timestamp = UpdatedAt()


class UserTable(UserExtraBase, PrimaryKeyBase, table=True):
    password: str | None
    enabled: bool = True


class User(UserExtraBase):
    pass


class UserWithEnabledStatus(UserExtraBase):
    enabled: bool


class RegisterUserRequest(UserBase):
    password: str = Field(
        min_length=8,
        max_length=64,
        regex=PASSWORD_REGEX,
    )


class CreateUserRequest(RegisterUserRequest):
    role: UserRole = UserRole.USER


class AdminCreateUserRequest(CreateUserRequest):
    @model_validator(mode="after")
    def validate_user_role(self):
        if self.role == UserRole.SUPERUSER:
            raise ValueError("Can't instantiate a Superuser user this way")
        return self


class UserPaginationResult(Base):
    items: list[UserWithEnabledStatus]
    size: int
    page: int
    count: int


class UserCount(Base):
    count: int


class PatchUserRoleRequest(Base):
    for_user: SnowflakeIdRequireStr
    role: UserRole

    @model_validator(mode="after")
    def validate_user_role(self):
        if self.role == UserRole.SUPERUSER:
            raise ValueError("Can't instantiate a Superuser user this way")
        return self
