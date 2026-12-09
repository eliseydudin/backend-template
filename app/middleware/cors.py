from fastapi.middleware.cors import CORSMiddleware as _CORSMiddleware
from starlette.types import ASGIApp

from app.settings import settings


def _get_allowed_origins() -> list[str]:
    base = ["http://localhost:5173", "http://localhost:8000"]
    if settings.base_domain:
        base += [
            f"http://{settings.base_domain}",
            f"https://{settings.base_domain}",
        ]
    return base


class CORSMiddleware(_CORSMiddleware):
    """
    Same as `fastapi.middleware.cors.CORSMiddleware`, but with pre-configured
    parameters.
    """

    def __init__(self, app: ASGIApp) -> None:
        super().__init__(
            app,
            allow_origins=_get_allowed_origins(),
            allow_methods=["*"],
            allow_headers=["*"],
            allow_credentials=True,
        )
