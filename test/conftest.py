import secrets

import pytest
from asgi_lifespan import LifespanManager
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient, Auth, Request

from app.main import app as base_app
from app.settings import settings


class BearerAuth(Auth):
    def __init__(self, access_token: str) -> None:
        self.access_token = access_token

    def auth_flow(self, request: Request):
        request.headers["Authorization"] = f"Bearer {self.access_token}"
        yield request


async def authenticate_client(
    client: AsyncClient,
    username: str | None,
    password: str | None,
):
    result = await client.post(
        "/auth/login",
        data={
            "username": username,
            "password": password,
            "grant_type": "password",
        },
    )
    assert result.status_code == 200
    auth = BearerAuth(result.json()["access_token"])
    client.auth = auth
    return client


@pytest.fixture(scope="session")
async def app():
    async with LifespanManager(base_app) as manager:
        yield manager.app


@pytest.fixture(scope="function")
async def client(app: FastAPI):
    transport = ASGITransport(app)
    async with AsyncClient(
        transport=transport,
        base_url="http://0.0.0.0:8000",
    ) as client:
        yield client


@pytest.fixture(scope="function")
async def superuser_client(client: AsyncClient):
    yield await authenticate_client(
        client,
        settings.superuser_username,
        settings.superuser_password,
    )


@pytest.fixture(scope="function")
async def registered_client(
    client: AsyncClient,
    unique_registered_username: str,
    unique_password: str,
):
    yield await authenticate_client(
        client,
        unique_registered_username,
        unique_password,
    )


@pytest.fixture(scope="session")
def unique_username() -> str:
    return "user_" + secrets.token_urlsafe(8)


@pytest.fixture(scope="session")
def unique_password() -> str:
    return secrets.token_urlsafe(8)


@pytest.fixture(scope="session")
def unique_registered_username() -> str:
    return "reguser_" + secrets.token_urlsafe(8)
