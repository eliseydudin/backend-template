import logging
from typing import Any

from fastapi_cli.utils.cli import FastAPIStyle
from rich_toolkit import RichToolkit
from uvicorn.logging import DefaultFormatter

from app.settings import settings


class CustomFormatter(DefaultFormatter):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.toolkit = get_rich_toolkit()

    def formatMessage(self, record: logging.LogRecord) -> str:
        message = record.getMessage()
        result = self.toolkit.print_as_string(
            message,
            emoji=_get_log_bullet(record.levelname),
        )
        return result


LOG_LEVEL_COLORS = {
    "debug": "#04d1f9",
    "info": "#a48cf2",
    "warning": "#f1fc79",
    "warn": "#f1fc79",
    "error": "#f16c75",
    "critical": "#f0313e",
    "fatal": "#f0313e",
}


def _get_log_bullet(level: str) -> str:
    color = LOG_LEVEL_COLORS.get(level.lower(), "dim")

    return f"[{color}]█[/{color}]"


class BackendStyle(FastAPIStyle):
    pass


def get_rich_toolkit() -> RichToolkit:
    return RichToolkit(style=BackendStyle())


def setup_logger(logger: logging.Logger):
    handler = logging.StreamHandler()
    handler.setFormatter(CustomFormatter())
    logger.addHandler(handler)
    logger.level = logging.DEBUG if settings.debug else logging.INFO


get_logger = logging.getLogger

__all__ = [
    "get_logger",
    "setup_logger",
]
