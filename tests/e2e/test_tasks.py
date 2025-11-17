# tests/e2e/test_tasks.py
"""E2E tests for task endpoints."""
import pytest
from datetime import date, timedelta
from httpx import AsyncClient


@pytest.mark.anyio
async def test_create_task_past_due_date(client: AsyncClient, auth_headers: dict):
    """Test creating task with past due_date -> 422."""
    # First create a project
    proj_response = await client.post(
        "/api/v1/projects/",
        json={"name": "Test Project"},
        headers=auth_headers
    )
    project_id = proj_response.json()["id"]
    
    # Try to create task with past due date
    task_payload = {
        "title": "Task with past date",
        "due_date": (date.today() - timedelta(days=1)).isoformat(),
        "status": "draft"
    }
    r = await client.post(
        f"/api/v1/projects/{project_id}/tasks/",
        json=task_payload,
        headers=auth_headers,
        follow_redirects=True
    )
    assert r.status_code == 422


@pytest.mark.anyio
async def test_create_task_active_without_assignee(client: AsyncClient, auth_headers: dict):
    """Test creating active task without assignee -> 422."""
    # First create a project
    proj_response = await client.post(
        "/api/v1/projects/",
        json={"name": "Test Project"},
        headers=auth_headers
    )
    project_id = proj_response.json()["id"]
    
    # Create invalid Task (active + no assignee -> should fail)
    task_payload = {
        "title": "Task without assignee",
        "status": "active",
        "priority": 3,
        "due_date": (date.today() + timedelta(days=7)).isoformat()
    }
    r = await client.post(
        f"/api/v1/projects/{project_id}/tasks/",
        json=task_payload,
        headers=auth_headers,
        follow_redirects=True
    )
    assert r.status_code == 422
    detail = r.json()["detail"]
    # Pydantic validation errors come as list, custom ValidationError as dict
    assert isinstance(detail, list) or isinstance(detail, dict)
    if isinstance(detail, list):
        error_msg = str(detail[0].get("msg", ""))
    else:
        # Check standardized error format
        assert "code" in detail
        assert "message" in detail
        assert "fields" in detail
        error_msg = str(detail.get("message", ""))
    assert "assignee" in error_msg.lower() or "assignee_id" in error_msg.lower()


@pytest.mark.anyio
async def test_create_task_success(client: AsyncClient, auth_headers: dict, test_user: dict):
    """Test successful task creation."""
    # First create a project
    proj_response = await client.post(
        "/api/v1/projects/",
        json={"name": "Test Project"},
        headers=auth_headers
    )
    project_id = proj_response.json()["id"]
    
    # Create valid Task (provide assignee_id)
    task_payload = {
        "title": "Test Task",
        "status": "active",
        "priority": 3,
        "assignee_id": test_user["id"],
        "due_date": (date.today() + timedelta(days=7)).isoformat()
    }
    r = await client.post(
        f"/api/v1/projects/{project_id}/tasks/",
        json=task_payload,
        headers=auth_headers,
        follow_redirects=True
    )
    assert r.status_code == 201
    task = r.json()
    assert task["title"] == "Test Task"
    assert task["status"] == "active"
    assert task["assignee_id"] == test_user["id"]


@pytest.mark.anyio
async def test_get_task_by_id(client: AsyncClient, auth_headers: dict, test_user: dict):
    """Test getting a task by ID."""
    # Create a project
    proj_response = await client.post(
        "/api/v1/projects/",
        json={"name": "Test Project"},
        headers=auth_headers
    )
    project_id = proj_response.json()["id"]
    
    # Create a task
    task_payload = {
        "title": "Test Task",
        "status": "draft",
        "priority": 3
    }
    create_response = await client.post(
        f"/api/v1/projects/{project_id}/tasks/",
        json=task_payload,
        headers=auth_headers
    )
    task_id = create_response.json()["id"]
    
    # Get the task
    r = await client.get(
        f"/api/v1/projects/{project_id}/tasks/{task_id}",
        headers=auth_headers
    )
    assert r.status_code == 200
    task = r.json()
    assert task["id"] == task_id
    assert task["title"] == "Test Task"


@pytest.mark.anyio
async def test_list_tasks_pagination(client: AsyncClient, auth_headers: dict):
    """Test tasks list endpoint returns paginated response."""
    # Create a project
    proj_r = await client.post(
        "/api/v1/projects/",
        json={"name": "Test Project"},
        headers=auth_headers
    )
    project_id = proj_r.json()["id"]
    
    # Create multiple tasks
    for i in range(5):
        await client.post(
            f"/api/v1/projects/{project_id}/tasks/",
            json={
                "title": f"Task {i}",
                "status": "draft",
                "priority": 3
            },
            headers=auth_headers
        )
    
    # Test pagination
    r = await client.get(
        f"/api/v1/projects/{project_id}/tasks/?skip=0&limit=3",
        headers=auth_headers
    )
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


@pytest.mark.anyio
async def test_update_task(client: AsyncClient, auth_headers: dict, test_user: dict):
    """Test updating a task."""
    # Create a project
    proj_response = await client.post(
        "/api/v1/projects/",
        json={"name": "Test Project"},
        headers=auth_headers
    )
    project_id = proj_response.json()["id"]
    
    # Create a task
    task_payload = {
        "title": "Original Task",
        "status": "draft",
        "priority": 3
    }
    create_response = await client.post(
        f"/api/v1/projects/{project_id}/tasks/",
        json=task_payload,
        headers=auth_headers
    )
    task_id = create_response.json()["id"]
    
    # Update the task (provide assignee_id when updating to active status)
    update_payload = {
        "title": "Updated Task",
        "status": "active",
        "priority": 5,
        "assignee_id": test_user["id"]
    }
    r = await client.patch(
        f"/api/v1/projects/{project_id}/tasks/{task_id}",
        json=update_payload,
        headers=auth_headers
    )
    assert r.status_code == 200
    task = r.json()
    assert task["title"] == "Updated Task"
    assert task["status"] == "active"
    assert task["priority"] == 5

