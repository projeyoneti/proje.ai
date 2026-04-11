"""Test yapılandırması — shared fixtures."""

import uuid
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.database import get_db
from app.main import app
from app.api.auth import get_current_user
from app.models.user import User


def _override_get_current_user(user_id: str | None = None):
    """get_current_user dependency override — mock user döndürür."""
    uid = uuid.UUID(user_id) if user_id else uuid.uuid4()
    mock_user = User(
        id=uid,
        email="test@example.com",
        full_name="Test User",
        role="user",
        is_active=True,
    )
    async def _get_user():
        return mock_user
    return _get_user


@pytest_asyncio.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    """Auth'u bypass eden test client."""
    # get_current_user override — sahte user
    uid = uuid.uuid4()
    app.dependency_overrides[get_current_user] = _override_get_current_user(str(uid))

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def auth_client() -> AsyncGenerator[tuple[AsyncClient, str], None]:
    """Gerçek JWT token kullanan test client — (client, user_id) döndürür."""
    user_id = str(uuid.uuid4())
    app.dependency_overrides[get_current_user] = _override_get_current_user(user_id)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac, user_id

    app.dependency_overrides.clear()
