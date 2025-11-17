# tests/e2e/test_flows.py
"""E2E tests for main end-to-end flows."""
import pytest
from datetime import date, timedelta
from httpx import AsyncClient


@pytest.mark.anyio
async def test_register_login_project_task_flow(client: AsyncClient):
    """Test the complete flow: register -> login -> create project -> create task -> fetch."""
    # 1) Register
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

    # 2) Login
    r = await client.post(
        "/api/v1/auth/token",
        data={"username": "sina", "password": "Str0ngPass!"}
    )
    assert r.status_code == 200
    token_data = r.json()
    assert "access_token" in token_data
    assert token_data["token_type"] == "bearer"
    headers = {"Authorization": f"Bearer {token_data['access_token']}"}

    # 3) Create Project (Auth required)
    proj_payload = {"name": "e2e Project", "description": "E2E test project"}
    r = await client.post("/api/v1/projects/", json=proj_payload, headers=headers)
    assert r.status_code == 201
    project = r.json()
    assert "id" in project
    assert project["name"] == "e2e Project"
    project_id = project["id"]

    # 4) Create invalid Task (active + no assignee -> should fail)
    task_payload = {
        "title": "Task without assignee",
        "status": "active",
        "priority": 3,
        "due_date": (date.today() + timedelta(days=7)).isoformat()
    }
    r = await client.post(
        f"/api/v1/projects/{project_id}/tasks/",
        json=task_payload,
        headers=headers,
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

    # 5) Create valid Task (provide assignee_id)
    task_payload["assignee_id"] = user["id"]
    r = await client.post(
        f"/api/v1/projects/{project_id}/tasks/",
        json=task_payload,
        headers=headers,
        follow_redirects=True
    )
    assert r.status_code == 201
    task = r.json()
    assert task["title"] == "Task without assignee"
    assert task["status"] == "active"
    assert task["assignee_id"] == user["id"]

    # 6) Fetch tasks (with pagination)
    r = await client.get(f"/api/v1/projects/{project_id}/tasks/", headers=headers, follow_redirects=True)
    assert r.status_code == 200
    response = r.json()
    assert "items" in response
    assert "meta" in response
    items = response["items"]
    assert isinstance(items, list)
    assert len(items) == 1
    assert items[0]["id"] == task["id"]
    # Check pagination metadata
    assert "total" in response["meta"]
    assert "page" in response["meta"]
    assert "size" in response["meta"]
    assert response["meta"]["total"] == 1
    assert response["meta"]["size"] == 1

