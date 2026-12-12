from uuid import UUID, uuid4

from pydantic.alias_generators import to_camel
from sqlalchemy.orm import declared_attr
from sqlmodel import BigInteger, Field, SQLModel

from app.lib.snowflake import DefaultSnowflakeId, SnowflakeId


class Base(SQLModel):
    model_config = {  # ty: ignore[invalid-assignment]
        "alias_generator": to_camel,
        "populate_by_name": True,
        "from_attributes": True,
        "regex_engine": "python-re",
    }

    @declared_attr.directive
    def __tablename__(cls) -> str:  # type: ignore[reportIncompatibleVariableOverride]
        typename = cls.__name__.lower()
        if not typename.endswith("table"):
            raise ValueError("all table models should end with 'table'")

        return typename.removesuffix("table")


class PrimaryKeyBase(Base):
    primary_key: int | None = Field(
        default=None,
        primary_key=True,
    )


class BigPrimaryKeyBase(Base):
    primary_key: int | None = Field(
        default=None,
        primary_key=True,
        sa_type=BigInteger,
    )


class UUIDBase(Base):
    id: UUID = Field(default_factory=uuid4)


class SnowflakeIdBase(Base):
    id: SnowflakeId = DefaultSnowflakeId()
