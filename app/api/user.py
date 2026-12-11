from sqlalchemy.exc import IntegrityError
from sqlalchemy.sql.functions import count
from sqlmodel import col, select

from app.api.hasher import hash_password
from app.db import Session, get_session_ctx
from app.lib.exceptions.http import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationError,
)
from app.lib.logger import get_logger
from app.lib.snowflake import SnowflakeId
from app.models.types.time import Timestamp
from app.models.user import (
    AdminCreateUserRequest,
    CreateUserRequest,
    PatchUserRoleRequest,
    RegisterUserRequest,
    UserCount,
    UserPaginationResult,
    UserRole,
    UserTable,
    UserWithEnabledStatus,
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


async def get_user_by_id(session: Session, id: SnowflakeId, check_enabled: bool = True):
    query = select(UserTable).where(UserTable.id == id)
    if check_enabled:
        query = query.where(UserTable.enabled)
    return await session.scalar(query)


async def get_user_by_name(session: Session, username: str, check_enabled: bool = True):
    query = select(UserTable).where(UserTable.username == username)
    if check_enabled:
        query = query.where(UserTable.enabled)
    return await session.scalar(query)


def is_user_an_administrator(user: UserTable):
    return user.role in (UserRole.ADMIN, UserRole.SUPERUSER)


async def get_total_user_count(session: Session, before: Timestamp):
    query = select(count()).select_from(UserTable).where(UserTable.created_at < before)
    return UserCount(count=await session.scalar(query) or 0)


async def paginate_users(
    session: Session,
    page: int,
    size: int,
    before: Timestamp,
) -> UserPaginationResult:
    query = (
        select(UserTable)
        .where(UserTable.created_at < before)
        .order_by(col(UserTable.created_at).desc())
        .limit(size)
        .offset(page * size)
    )
    users = [
        UserWithEnabledStatus.model_validate(user)
        for user in await session.scalars(query)
    ]

    return UserPaginationResult(
        items=users,
        size=size,
        page=page,
        count=len(users),
    )


async def change_user_role(
    session: Session,
    admin: UserTable,
    request: PatchUserRoleRequest,
):
    if request.role == UserRole.SUPERUSER:
        raise ValidationError(
            errors=["Can't make the person a superuser via this endpoint"]
        )

    user = await get_user_by_id(session, request.for_user, check_enabled=False)
    if not user:
        raise NotFoundError

    if is_user_an_administrator(admin) and admin.role != UserRole.SUPERUSER:
        raise ForbiddenError(message="Can't change the role of this user")

    user.role = request.role
    session.add(user)
    await session.commit()
    await session.refresh(user)

    logger.info(
        "Admin %r (%s) has changed %r (%s)'s role to %r",
        admin.username,
        admin.id,
        user.username,
        user.id,
        user.role.value,
    )

    return user


async def delete_user(session: Session, user: UserTable):
    user.enabled = False
    session.add(user)
    await session.commit()


async def admin_delete_user(session: Session, admin: UserTable, user: UserTable):
    if is_user_an_administrator(admin) and admin.role != UserRole.SUPERUSER:
        raise ForbiddenError(message="Can't change the role of this user")

    await delete_user(session, user)
    logger.info(
        "Admin %r (%s) deleted the user %r (%s)",
        admin.username,
        admin.id,
        user.username,
        user.id,
    )


async def user_delete_self(session: Session, user: UserTable):
    await delete_user(session, user)
    logger.info(
        "User %r (%s) deleted their account",
        user.username,
        user.id,
    )
