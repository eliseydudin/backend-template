from datetime import datetime, timedelta
from typing import Any

import pytest
from httpx import AsyncClient

from app.settings import settings


async def test_admin_get_user_by(superuser_client: AsyncClient):
    me = await superuser_client.get("/auth/me")
    user_by_id = await superuser_client.get(f"/admin/users/id/{me.json()['id']}")
    user_by_name = await superuser_client.get(
        f"/admin/users/name/{settings.superuser_username}"
    )

    assert user_by_name.json() == user_by_id.json()


async def test_admin_pagination(superuser_client: AsyncClient):
    me = await superuser_client.get("/auth/me")
    delay = timedelta(milliseconds=10)
    before_date = datetime.fromisoformat(me.json()["createdAt"]) + delay
    before_date_str = before_date.isoformat()

    paginated = await superuser_client.get(
        "/admin/users",
        params={"before": before_date_str},
    )
    count = await superuser_client.get(
        "/admin/users/count",
        params={"before": before_date_str},
    )
    paginated_data: dict[str, Any] = paginated.json()

    assert count.json()["count"] == 1
    assert paginated_data["page"] == 0
    assert paginated_data["size"] == 20
    assert paginated_data["count"] == 1
    assert paginated_data["items"][0] == {**me.json(), "enabled": True}


@pytest.mark.run("first")
async def test_user_creation(
    superuser_client: AsyncClient,
    unique_username: str,
    unique_password: str,
):
    user_response = await superuser_client.post(
        "/admin/users/new",
        json={
            "username": unique_username,
            "password": unique_password,
            "role": "User",
        },
    )
    assert user_response.status_code == 201
    assert user_response.json()["username"] == unique_username


async def test_change_user_role(
    superuser_client: AsyncClient,
    unique_username: str,
):
    response = await superuser_client.get(f"/admin/users/name/{unique_username}")
    user_id: str = response.json()["id"]
    user_response = await superuser_client.patch(
        f"/admin/users/id/{user_id}/role",
        params={"to": "Admin"},
    )
    print(user_response.json())
    assert user_response.status_code == 200
    assert user_response.json()["role"] == "Admin"


@pytest.mark.run("last")
async def test_user_deletion(
    superuser_client: AsyncClient,
    unique_username: str,
):
    response = await superuser_client.get(f"/admin/users/name/{unique_username}")
    user_id: str = response.json()["id"]
    deletion_response = await superuser_client.delete(f"/admin/users/id/{user_id}")
    assert deletion_response.status_code == 204

    user_account = await superuser_client.get(f"/admin/users/id/{user_id}")
    assert user_account.status_code == 200
    assert not user_account.json()["enabled"]
