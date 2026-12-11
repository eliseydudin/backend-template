from typing import Any

from httpx import AsyncClient

from app.settings import settings


async def test_user_get_me_anauthorized(client: AsyncClient):
    response = await client.get("/auth/me")
    assert response.status_code == 401


async def test_superuser_get_me(superuser_client: AsyncClient):
    response = await superuser_client.get("/auth/me")
    data: dict[str, Any] = response.json()

    assert response.status_code == 200
    assert data["role"] == "Superuser"
    assert data["username"] == settings.superuser_username
