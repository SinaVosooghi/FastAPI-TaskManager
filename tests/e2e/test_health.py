# tests/e2e/test_health.py
"""E2E tests for health check endpoint."""
import pytest
from httpx import AsyncClient


@pytest.mark.anyio
async def test_health_endpoint(client: AsyncClient):
    """Test health check endpoint."""
    r = await client.get("/health")
    assert r.status_code == 200
    health_data = r.json()
    assert health_data["status"] == "healthy"
    assert "service" in health_data
    assert "version" in health_data
    assert "database" in health_data

