# tests/e2e/test_auth.py
"""E2E tests for authentication endpoints."""
import pytest
from httpx import AsyncClient


@pytest.mark.anyio
async def test_register_user_success(client: AsyncClient):
    """Test successful user registration."""
    payload = {
        "username": "sina",
        "email": "sina@example.com",
        "password": "Str0ngPass!"
    }
    r = await client.post("/api/v1/auth/register", json=payload)
    assert r.status_code == 201
    user = r.json()
    assert "id" in user
    assert user["username"] == "sina"
    assert "email" in user
    assert "created_at" in user


@pytest.mark.anyio
async def test_register_short_username(client: AsyncClient):
    """Test registration with short username -> 422."""
    payload = {
        "username": "ab",  # Too short (min 3)
        "email": "test@example.com",
        "password": "Str0ngPass!"
    }
    r = await client.post("/api/v1/auth/register", json=payload)
    assert r.status_code == 422


@pytest.mark.anyio
async def test_register_extra_fields(client: AsyncClient):
    """Test registration with extra fields -> 422 (extra='forbid')."""
    payload = {
        "username": "testuser",
        "email": "test@example.com",
        "password": "Str0ngPass!",
        "extra_field": "should be rejected"
    }
    r = await client.post("/api/v1/auth/register", json=payload)
    assert r.status_code == 422


@pytest.mark.anyio
async def test_login_success(client: AsyncClient):
    """Test successful login and token retrieval."""
    # First register a user
    payload = {
        "username": "testuser",
        "email": "test@example.com",
        "password": "Str0ngPass!"
    }
    r = await client.post("/api/v1/auth/register", json=payload)
    assert r.status_code == 201
    
    # Then login
    r = await client.post(
        "/api/v1/auth/token",
        data={"username": "testuser", "password": "Str0ngPass!"}
    )
    assert r.status_code == 200
    token_data = r.json()
    assert "access_token" in token_data
    assert token_data["token_type"] == "bearer"


@pytest.mark.anyio
async def test_register_duplicate_username(client: AsyncClient):
    """Test registering duplicate username -> 400 integrity error."""
    payload = {
        "username": "testuser",
        "email": "test@example.com",
        "password": "Str0ngPass!"
    }
    r = await client.post("/api/v1/auth/register", json=payload)
    assert r.status_code == 201
    
    # Try to register duplicate username
    r = await client.post("/api/v1/auth/register", json=payload)
    assert r.status_code == 400
    detail = r.json()["detail"]
    assert "code" in detail
    assert "message" in detail
    assert "fields" in detail
    assert detail["code"] == "integrity_error"
    assert "already exists" in detail["message"].lower()

