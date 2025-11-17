# End-to-End Tests — Objective & Plan

## Objective
Provide a small, deterministic, high-value E2E test-suite that proves:
- The system implements authentication and RBAC basics.
- Pydantic validation behavior is enforced (including extra='forbid', field & model validators).
- Critical flows work end-to-end: register → login → create project → create task → read/list.
- Error handling and response schemas are stable and predictable.
- CI pipeline runs the same E2E tests in a reproducible environment.

## Scope (minimal, high-value)
- Auth: register, login, token refresh (if provided).
- Projects: create, fetch, list, access control (only owner/member).
- Tasks: create with validation rules (e.g., due_date cannot be past; active tasks require assignee), list, update status.
- Validation edge-cases: missing required fields, additional unexpected fields (extra), invalid types.
- Observability: validate response headers (X-Request-ID) and standardized error format.

## Acceptance Criteria (examples)
- POST /auth/register with valid payload returns 201 and a UserOut shape.
- POST /projects/ without auth returns 401 with standardized error format `{"detail": {"code": "...", "message": "...", "fields": {}}}`.
- POST /projects/ with valid JWT returns 201 and project has expected fields.
- GET /projects/ returns paginated response with `{"items": [...], "meta": {"total": N, "page": 1, "size": N}}`.
- POST /projects/{id}/tasks with future due_date and active status + missing assignee -> 422 with clear error message.
- Requests containing extra fields in the body produce 422 or are rejected per API contract.
- All responses include X-Request-ID header for tracing.

## Test Matrix (happy & sad paths)
- Happy: register -> login -> create project -> create valid task -> fetch tasks.
- Sad: register with short username -> 422.
- Sad: create task with active status and no assignee -> 422 and specific message.
- Sad: send body with an extra unexpected field -> 422 (because extra='forbid').
- Concurrency smoke: create 10 tasks in parallel and ensure DB integrity (optional).

## Test Environment
- Use the same app code in tests (ASGI) with an in-memory or temporary SQLite DB (migrations applied in test setup).
- Use asgi_lifespan.LifespanManager or TestClient for startup/shutdown lifecycle.
- Tests must be idempotent and isolated. Prefer fixtures to create & tear down DB state.
- CI should run tests in a container: python:3.11 image, install deps, run migrations, execute tests.

## Example pytest E2E file

```python
# tests/e2e/test_e2e.py
import pytest
from datetime import date, timedelta
from httpx import AsyncClient
from asgi_lifespan import LifespanManager
from app.main import app  # your FastAPI app
from app.core.config import settings

@pytest.mark.anyio
async def test_register_login_project_task_flow():
    async with LifespanManager(app):
        async with AsyncClient(app=app, base_url="http://testserver") as ac:
            # 1) Register
            payload = {"username": "sina", "email": "sina@example.com", "password": "Str0ngPass!"}
            r = await ac.post("/auth/register", json=payload)
            assert r.status_code == 201
            user = r.json()
            assert "id" in user and user["username"] == "sina"

            # 2) Login
            r = await ac.post("/auth/token", data={"username": "sina", "password": "Str0ngPass!"})
            assert r.status_code == 200
            token = r.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}

            # 3) Create Project (Auth required)
            proj_payload = {"name": "e2e Project", "description": "E2E test project"}
            r = await ac.post("/projects/", json=proj_payload, headers=headers)
            assert r.status_code == 201
            project = r.json()
            project_id = project["id"]

            # 4) Create invalid Task (active + no assignee -> should fail)
            task_payload = {
                "title": "Task without assignee",
                "status": "active",
                "priority": 3,
                "due_date": (date.today() + timedelta(days=7)).isoformat()
            }
            r = await ac.post(f"/projects/{project_id}/tasks", json=task_payload, headers=headers)
            assert r.status_code == 422
            assert "assignee_id" in r.json()["detail"][0]["msg"] or "assignee" in str(r.json())

            # 5) Create valid Task (provide assignee_id)
            # Note: assume the creating user has id 1 (or fetch user id earlier)
            task_payload["assignee_id"] = user["id"]
            r = await ac.post(f"/projects/{project_id}/tasks", json=task_payload, headers=headers)
            assert r.status_code == 201
            task = r.json()
            assert task["title"] == "Task without assignee"

            # 6) Fetch tasks (paginated response)
            r = await ac.get(f"/projects/{project_id}/tasks", headers=headers)
            assert r.status_code == 200
            response = r.json()
            assert "items" in response
            assert "meta" in response
            assert response["meta"]["total"] >= 1
```

## CI Integration

Add e2e job to pipeline after unit tests and migrations are applied.

Use a job that:
- Builds the backend image (or uses venv).
- Runs alembic migrations against test DB (sqlite file or ephemeral Postgres).
- Executes pytest tests/e2e/ with -k e2e marker.
- Fail the pipeline on any test failure.

## Notes

Keep the E2E suite small and focused: end-to-end verification, not exhaustive unit coverage.

Failures should be actionable and deterministic. Use stable test data and deterministic timestamps.

