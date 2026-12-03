from sqlalchemy.exc import IntegrityError
from sqlmodel import select

from app.core.hasher import hash_password
from app.db import Session, get_session_ctx
from app.lib.exceptions.http import ConflictError
from app.lib.logger import get_logger
from app.lib.snowflake import SnowflakeId
from app.models.user import (
    AdminCreateUserRequest,
    CreateUserRequest,
    RegisterUserRequest,
    UserRole,
    UserTable,
)
from app.settings import settings

logger = get_logger(__name__)


async def create_user(session: Session, request: CreateUserRequest):
    user = UserTable.model_validate(
        request,
        update={
            "password": hash_password(request.password),
        },
    )
    try:
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user
    except IntegrityError:
        raise ConflictError(message="user with this name already exists")


async def register_user(session: Session, request: RegisterUserRequest):
    user = await create_user(session, CreateUserRequest.model_validate(request))
    logger.info("User %r (%s) has registered their account", user.username, user.id)
    return user


async def admin_create_user(
    session: Session,
    admin: UserTable,
    request: AdminCreateUserRequest,
):
    user = await create_user(session, request)
    logger.info(
        "Admin %r (%s) has created the account %r (%s)",
        admin.username,
        admin.id,
        user.username,
        user.id,
    )
    return user


async def get_superuser(session: Session):
    query = select(UserTable).where(UserTable.role == UserRole.SUPERUSER)
    return await session.scalar(query)


async def create_superuser():
    username, password = (settings.superuser_username, settings.superuser_password)
    async with get_session_ctx() as session:
        if user := await get_superuser(session):
            logger.warning(
                "A superuser (%r) already exists in the database, consider removing the credentials "
                "from .env",
                user.username,
            )
        else:
            if not username or not password:
                logger.warning(
                    "No superuser exists in the database and no credentials "
                    "were found to create it"
                )
                return

            user = await create_user(
                session,
                CreateUserRequest(
                    username=username,
                    password=password,
                    role=UserRole.SUPERUSER,
                ),
            )
            logger.info(
                "System has created a superuser %r (%s)",
                user.username,
                user.id,
            )


async def get_user_by_id(session: Session, id: SnowflakeId):
    return await session.scalar(
        select(UserTable).where(
            UserTable.id == id,
            UserTable.enabled,
        )
    )


async def get_user_by_name(session: Session, username: str):
    return await session.scalar(
        select(UserTable).where(
            UserTable.username == username,
            UserTable.enabled,
        )
    )


def is_user_an_administrator(user: UserTable):
    return user.role in (UserRole.ADMIN, UserRole.SUPERUSER)
