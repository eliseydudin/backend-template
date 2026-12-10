from typing import Literal

from fastapi import APIRouter, Query

from app.api.auth import CurrentAdmin
from app.api.user import (
    admin_create_user,
    admin_delete_user,
    change_user_role,
    get_total_user_count,
    get_user_by_id,
    get_user_by_name,
    paginate_users,
)
from app.db.connection import SessionDep
from app.lib.exceptions.http import (
    AuthorizationError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
)
from app.lib.responses import responses
from app.lib.snowflake import SnowflakeId
from app.models.types.normalized_string import NormalizedStr
from app.models.types.time import Timestamp, utc_now
from app.models.user import (
    AdminCreateUserRequest,
    PatchUserRoleRequest,
    User,
    UserCount,
    UserPaginationResult,
    UserRole,
    UserWithEnabledStatus,
)

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get(
    "/users",
    responses=responses(AuthorizationError, ForbiddenError),
    status_code=200,
)
async def get_paginated_users(
    _admin: CurrentAdmin,
    session: SessionDep,
    page: int = Query(ge=0, default=0),
    size: int = Query(ge=1, le=20, default=20),
    before: Timestamp = Query(default_factory=utc_now),
) -> UserPaginationResult:
    return await paginate_users(session, page, size, before)


@router.get(
    "/users/count",
    responses=responses(AuthorizationError, ForbiddenError),
    status_code=200,
)
async def get_user_count(
    _admin: CurrentAdmin,
    session: SessionDep,
    before: Timestamp = Query(default_factory=utc_now),
) -> UserCount:
    return await get_total_user_count(session, before)


@router.post(
    "/users/new",
    responses=responses(AuthorizationError, ForbiddenError, ConflictError),
    status_code=201,
)
async def create_new_user(
    admin: CurrentAdmin,
    session: SessionDep,
    request: AdminCreateUserRequest,
) -> User:
    new_user = await admin_create_user(session, admin, request)
    return User.model_validate(new_user)


@router.get(
    "/users/id/{id}",
    responses=responses(AuthorizationError, ForbiddenError, NotFoundError),
    status_code=200,
)
async def admin_get_user_by_id(
    _admin: CurrentAdmin,
    session: SessionDep,
    id: SnowflakeId,
) -> UserWithEnabledStatus:
    user = await get_user_by_id(session, id, check_enabled=False)
    if not user:
        raise NotFoundError
    return UserWithEnabledStatus.model_validate(user)


@router.delete(
    "/users/id/{id}",
    responses=responses(AuthorizationError, ForbiddenError, NotFoundError),
    status_code=204,
)
async def admin_delete_user_by_id(
    admin: CurrentAdmin,
    id: SnowflakeId,
    session: SessionDep,
):
    user = await get_user_by_id(session, id)
    if not user:
        raise NotFoundError
    await admin_delete_user(session, admin, user)


@router.patch(
    "/users/id/{id}/role",
    responses=responses(AuthorizationError, ForbiddenError),
    status_code=200,
)
async def admin_change_role_by_id(
    admin: CurrentAdmin,
    session: SessionDep,
    id: SnowflakeId,
    to: Literal[UserRole.USER, UserRole.ADMIN] = Query(default=UserRole.USER),
) -> UserWithEnabledStatus:
    user = await change_user_role(
        session,
        admin,
        PatchUserRoleRequest(for_user=id, role=to),
    )
    return UserWithEnabledStatus.model_validate(user)


@router.get(
    "/users/name/{name}",
    responses=responses(AuthorizationError, ForbiddenError, NotFoundError),
    status_code=200,
)
async def admin_get_user_by_name(
    _admin: CurrentAdmin,
    session: SessionDep,
    name: NormalizedStr,
) -> UserWithEnabledStatus:
    user = await get_user_by_name(session, name, check_enabled=False)
    if not user:
        raise NotFoundError
    return UserWithEnabledStatus.model_validate(user)
