from typing import Annotated, Any, TypeIs

from pydantic_core import MISSING
from sqlmodel import Field

type MaybeMissing[T] = Annotated[T | MISSING, Field(default=MISSING)]


def is_missing(value: MaybeMissing[Any]) -> TypeIs[MISSING]:
    return value is MISSING
