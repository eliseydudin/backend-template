import pytest
from httpx import AsyncClient


@pytest.mark.run("first")
async def test_account_registration(
    client: AsyncClient,
    unique_registered_username: str,
    unique_password: str,
):
    response = await client.post(
        "/auth/register",
        json={
            "username": unique_registered_username,
            "password": unique_password,
        },
    )

    assert response.status_code == 201
    assert response.json()["username"] == unique_registered_username


async def test_account_get_me(
    registered_client: AsyncClient,
    unique_registered_username: str,
):
    response = await registered_client.get("/auth/me")
    assert response.status_code == 200
    assert response.json()["username"] == unique_registered_username


@pytest.mark.run("last")
async def test_account_deletion(registered_client: AsyncClient):
    response = await registered_client.delete("/auth/me")
    assert response.status_code == 204
