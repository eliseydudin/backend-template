from collections.abc import Sequence
from enum import auto
from typing import Any, ClassVar

from fastapi.exceptions import RequestValidationError
from pydantic import TypeAdapter
from pydantic.alias_generators import to_camel
from pydantic.dataclasses import dataclass
from sqlmodel import Field

from app.models.types.pascal_case_enum import PascalCaseEnum
from app.models.types.time import Timestamp, utc_now


class ErrorCode(PascalCaseEnum):
    ERROR_OCCURED = auto()
    AUTHORIZATION_ERROR = auto()
    NOT_FOUND = auto()
    CONFLICT = auto()
    VALIDATION_FAILED = auto()
    USERNAME_IS_ALREADY_IN_USE = auto()


@dataclass(kw_only=True, config={"alias_generator": to_camel})
class HTTPException(Exception):
    status_code: ClassVar[int] = 400

    message: str | None = Field(
        default=None, schema_extra={"examples": [None, "An error occured"]}
    )
    detail: dict[str, Any] | None = Field(default=None, schema_extra={"examples": [{}]})
    occured_at: Timestamp = Field(default_factory=utc_now)
    error_code: ErrorCode = ErrorCode.ERROR_OCCURED

    def dump_python(self) -> Any:
        return TypeAdapter(type(self)).dump_python(
            self,
            mode="json",
            by_alias=True,
            exclude_none=True,
        )


@dataclass
class BadRequestError(HTTPException):
    pass


@dataclass
class AuthorizationError(HTTPException):
    status_code = 401
    error_code: ErrorCode = ErrorCode.AUTHORIZATION_ERROR


@dataclass
class ForbiddenError(HTTPException):
    status_code = 403
    error_code: ErrorCode = ErrorCode.AUTHORIZATION_ERROR


@dataclass
class NotFoundError(HTTPException):
    status_code = 404
    error_code: ErrorCode = ErrorCode.NOT_FOUND


@dataclass
class ConflictError(HTTPException):
    status_code = 409
    error_code: ErrorCode = ErrorCode.CONFLICT


@dataclass
class GoneError(HTTPException):
    status_code = 410
    error_code: ErrorCode = ErrorCode.NOT_FOUND


@dataclass
class InternalServerError(HTTPException):
    status_code = 500


@dataclass
class ServiceUnavailableError(HTTPException):
    status_code = 503


@dataclass(kw_only=True, config={"alias_generator": to_camel})
class ValidationError(HTTPException):
    errors: Sequence[Any] = Field(schema_extra={"examples": [[]]})
    status_code = 422
    error_code: ErrorCode = ErrorCode.VALIDATION_FAILED

    @classmethod
    def strip_context(cls, error: Any):
        if isinstance(error, dict) and error.get("ctx") is not None:
            del error["ctx"]
        return error

    @classmethod
    def from_fastapi(cls, validation_error: RequestValidationError):
        return ValidationError(
            errors=[cls.strip_context(err) for err in validation_error.errors()]
        )
