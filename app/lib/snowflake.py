from datetime import UTC, datetime, timedelta
from typing import Annotated, Any

from pydantic import (
    PlainSerializer,
    PlainValidator,
)
from sqlmodel import BigInteger, Field

from app.settings import settings

BASE_EPOCH = datetime(2026, 1, 1, tzinfo=UTC)


class IdWorker:
    __slots__ = (
        "epoch",
        "id_count",
        "last_memoized_time",
    )

    UNIQUE_ID_MASK = 2**12 - 1

    def __init__(self, *, epoch: datetime | None = None) -> None:
        self.epoch = epoch or datetime.fromtimestamp(0, UTC)
        assert self.epoch.tzinfo, "id worker needs a non-naive epoch"

        self.last_memoized_time = datetime.now(UTC)
        self.id_count = 0

    def generate(self) -> int:
        current_time = datetime.now(UTC)

        if current_time.time() > self.last_memoized_time.time():
            self.last_memoized_time = current_time
            self.id_count = 0
        else:
            self.id_count += 1

        delta = current_time - self.epoch
        delta_as_ms = int(delta / timedelta(milliseconds=1))
        delta_limited = delta_as_ms & 0b11111111111111111111111111111111111111111

        unique_id = self.id_count % IdWorker.UNIQUE_ID_MASK

        return (delta_limited << (10 + 12)) | (settings.machine_id << 12) | unique_id


id_worker = IdWorker(epoch=BASE_EPOCH)


SnowflakeId = Annotated[
    int,
    Field(
        ge=0,
        sa_type=BigInteger,
        schema_extra={
            "examples": ["1569630991614703132"],
        },
        unique=True,
    ),
    PlainSerializer(str),
]


def DefaultSnowflakeId() -> Any:
    return Field(
        ge=0,
        default_factory=id_worker.generate,
        sa_type=BigInteger,
        unique=True,
    )


def validate_str_only(obj: Any):
    if isinstance(obj, str):
        return int(obj)

    raise ValueError("an integer input is expected")


SnowflakeIdRequireStr = Annotated[
    int,
    Field(
        ge=0,
        sa_type=BigInteger,
        schema_extra={
            "examples": ["1569630991614703132"],
        },
        unique=True,
    ),
    PlainSerializer(str),
    PlainValidator(validate_str_only, json_schema_input_type=str),
]
