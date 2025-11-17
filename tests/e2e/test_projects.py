# tests/e2e/test_projects.py
"""E2E tests for project endpoints."""
import pytest
from httpx import AsyncClient


@pytest.mark.anyio
async def test_create_project_without_auth(client: AsyncClient):
    """Test creating project without auth -> 401."""
    payload = {"name": "Test Project"}
    r = await client.post("/api/v1/projects/", json=payload)
    assert r.status_code == 401


@pytest.mark.anyio
async def test_create_project_success(client: AsyncClient, auth_headers: dict):
    """Test successful project creation with authentication."""
    payload = {"name": "Test Project", "description": "Test description"}
    r = await client.post("/api/v1/projects/", json=payload, headers=auth_headers)
    assert r.status_code == 201
    project = r.json()
    assert "id" in project
    assert project["name"] == "Test Project"
    assert project["description"] == "Test description"


@pytest.mark.anyio
async def test_get_project_by_id(client: AsyncClient, auth_headers: dict):
    """Test getting a project by ID."""
    # Create a project first
    create_response = await client.post(
        "/api/v1/projects/",
        json={"name": "Test Project"},
        headers=auth_headers
    )
    project_id = create_response.json()["id"]
    
    # Get the project
    r = await client.get(f"/api/v1/projects/{project_id}", headers=auth_headers)
    assert r.status_code == 200
    project = r.json()
    assert project["id"] == project_id
    assert project["name"] == "Test Project"


@pytest.mark.anyio
async def test_list_projects_pagination(client: AsyncClient, auth_headers: dict):
    """Test projects list endpoint returns paginated response."""
    # Create multiple projects
    for i in range(5):
        await client.post(
            "/api/v1/projects/",
            json={"name": f"Project {i}", "description": f"Description {i}"},
            headers=auth_headers
        )
    
    # Test pagination
    r = await client.get("/api/v1/projects/?skip=0&limit=3", headers=auth_headers)
    assert r.status_code == 200
    response = r.json()
    
    # Check structure
    assert "items" in response
    assert "meta" in response
    assert isinstance(response["items"], list)
    
    # Check metadata
    meta = response["meta"]
    assert "total" in meta
    assert "page" in meta
    assert "size" in meta
    assert meta["total"] == 5
    assert meta["size"] == 3
    assert meta["page"] == 1  # (skip=0, limit=3) -> page 1
    
    # Test second page
    r = await client.get("/api/v1/projects/?skip=3&limit=3", headers=auth_headers)
    assert r.status_code == 200
    response = r.json()
    assert response["meta"]["size"] == 2  # Remaining items
    assert response["meta"]["page"] == 2  # (skip=3, limit=3) -> page 2


@pytest.mark.anyio
async def test_pagination_empty_results(client: AsyncClient, auth_headers: dict):
    """Test pagination with no results."""
    r = await client.get("/api/v1/projects/?skip=0&limit=10", headers=auth_headers)
    assert r.status_code == 200
    response = r.json()
    assert response["items"] == []
    assert response["meta"]["total"] == 0
    assert response["meta"]["size"] == 0
    assert response["meta"]["page"] == 1

