"""
Auth route testleri — register, login, me.
"""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health(client: AsyncClient):
    """Health check endpoint çalışıyor olmalı."""
    r = await client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "healthy"


@pytest.mark.asyncio
async def test_register(client: AsyncClient):
    """Yeni kullanıcı kaydı başarılı olmalı."""
    r = await client.post("/api/auth/register", json={
        "email": "newuser@test.com",
        "password": "password123",
        "full_name": "New User",
    })
    assert r.status_code == 201
    data = r.json()
    assert "access_token" in data
    assert data["user"]["email"] == "newuser@test.com"


@pytest.mark.asyncio
async def test_register_duplicate_email(client: AsyncClient):
    """Aynı email ile ikinci kayıt 400 dönmeli."""
    await client.post("/api/auth/register", json={
        "email": "dup@test.com",
        "password": "password123",
        "full_name": "First",
    })
    r = await client.post("/api/auth/register", json={
        "email": "dup@test.com",
        "password": "password456",
        "full_name": "Second",
    })
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_login(client: AsyncClient):
    """Doğru bilgilerle giriş yapılmalı."""
    await client.post("/api/auth/register", json={
        "email": "login@test.com",
        "password": "password123",
        "full_name": "Login User",
    })
    r = await client.post("/api/auth/login", json={
        "email": "login@test.com",
        "password": "password123",
    })
    assert r.status_code == 200
    assert "access_token" in r.json()


@pytest.mark.asyncio
async def test_login_wrong_password(client: AsyncClient):
    """Yanlış şifre 401 dönmeli."""
    await client.post("/api/auth/register", json={
        "email": "wrong@test.com",
        "password": "correct",
        "full_name": "Wrong",
    })
    r = await client.post("/api/auth/login", json={
        "email": "wrong@test.com",
        "password": "wrong",
    })
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_login_nonexistent(client: AsyncClient):
    """Kayıtlı olmayan kullanıcı 401 dönmeli."""
    r = await client.post("/api/auth/login", json={
        "email": "noone@test.com",
        "password": "password",
    })
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_get_me(client: AsyncClient):
    """Auth ile /me endpoint çalışmalı (conftest'te override edilmiş)."""
    r = await client.get("/api/auth/me")
    assert r.status_code == 200
    data = r.json()
    assert "email" in data


@pytest.mark.asyncio
async def test_get_me_returns_mock_user(client: AsyncClient):
    """get_current_user override edilmiş user'ı döndürmeli."""
    r = await client.get("/api/auth/me")
    assert r.status_code == 200
    data = r.json()
    assert data["email"] == "test@example.com"
    assert data["full_name"] == "Test User"
