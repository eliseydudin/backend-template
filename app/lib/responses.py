from dataclasses import dataclass
from typing import Any

from app.lib.exceptions.http import (
    HTTPException,
    InternalServerError,
    ValidationError,
)


@dataclass
class Content:
    """
    Represents `Content-Type` of a FastAPI route.
    ```python
    cont = Content(200, "image/png")
    # this means that when the route returns the HTTP code 200 it responds with a PNG image.
    ```
    """

    status_code: int
    content_type: str


def responses(*args: Content | type[HTTPException]):
    """
    Construct responses for a FastAPI route.
    """

    result: dict[str | int, Any] = {}
    for arg in (*args, InternalServerError, ValidationError):
        if isinstance(arg, Content):
            if result.get(arg.status_code) is None:
                result[arg.status_code] = {"content": {}}
            result[arg.status_code]["content"][arg.content_type] = {}
        else:
            result[arg.status_code] = {"model": arg}
    return result
