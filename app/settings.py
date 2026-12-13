from os import path

from pydantic import field_validator, model_validator
from pydantic_extra_types.dsn import PostgresDsn
from pydantic_settings import BaseSettings
from sqlmodel import Field


class Settings(BaseSettings):
    model_config = {"env_file": ".env" if path.exists(".env") else None}

    database_url: PostgresDsn

    access_token_secret: str
    refresh_token_secret: str

    debug: bool = False

    base_domain: str | None = None
    cookie_domain: str | None = None

    superuser_username: str | None = None
    superuser_password: str | None = None

    machine_id: int = Field(ge=0, lt=1024)

    @field_validator("database_url", mode="after")
    @classmethod
    def validate_database_url(cls, value: PostgresDsn):
        if value.scheme != "postgresql+asyncpg":
            raise ValueError("currently only the 'asyncpg' driver is supported")
        return value

    @model_validator(mode="after")
    def validate_superuser_credentials(self):
        if (self.superuser_password is None) != (self.superuser_username is None):
            raise ValueError("invalid superuser credentials")

        return self


settings = Settings()  # type: ignore[reportCallIssue]
