# tests/conftest_docker.py
"""Pytest configuration for testing against dockerized application.

This conftest is used when running tests against a dockerized application.
Set TEST_BASE_URL environment variable to point to your dockerized app.
Default: http://localhost:8000

Usage:
    TEST_BASE_URL=http://localhost:8000 pytest tests/e2e/ -v
"""
import os
import pytest
from httpx import AsyncClient

# Base URL for dockerized app
DOCKER_BASE_URL = os.getenv("TEST_BASE_URL", "http://localhost:8000")


@pytest.fixture
async def client():
    """Create a test client that connects to dockerized app."""
    async with AsyncClient(base_url=DOCKER_BASE_URL, timeout=30.0) as ac:
        yield ac


@pytest.fixture
async def test_user(client: AsyncClient):
    """Create a test user and return user data."""
    payload = {
        "username": "testuser",
        "email": "test@example.com",
        "password": "TestPass123!"
    }
    response = await client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 201
    return response.json()


@pytest.fixture
async def auth_headers(client: AsyncClient, test_user):
    """Get authentication headers for test user."""
    response = await client.post(
        "/api/v1/auth/token",
        data={"username": test_user["username"], "password": "TestPass123!"}
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

