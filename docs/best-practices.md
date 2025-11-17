# Best Practices — Overall & Detailed Best Practices (Project-specific)

## 1. Project Structure

```
/backend
  /app
    /api              # routers (versioned: v1/)
      /v1
        users.py
        projects.py
        tasks.py
    /schemas          # Pydantic models (input/output)
      pydantic_models.py
    /models           # SQLAlchemy ORM models
      user.py
      project.py
      task.py
    /services         # business logic, unit-testable
      auth_service.py
      project_service.py
      task_service.py
    /core             # config, security, exceptions, responses
      config.py
      security.py
      exceptions.py
      responses.py    # reusable response utilities
    /db               # DB engine init, session, repositories, unit of work
      base.py
      session.py
      /repositories   # Repository pattern for data access
        base.py
        user_repository.py
        project_repository.py
        task_repository.py
      unit_of_work.py
    main.py
  /tests
    /unit
    /integration
    /e2e
  alembic.ini
  Dockerfile
  docker-compose.yml
  pyproject.toml
```

**Principle:** keep routers thin—only request/response + dependency wiring. Business logic in `services/`.

---

## 2. Configuration

- Use `pydantic-settings` (`BaseSettings`) for typed configuration.
- `env_file = ".env"` for local dev; in production supply env vars from secrets manager.
- Use `@lru_cache` on `get_settings()` to avoid repeated parsing.
- Keep secrets out of the repo.

```python
# example quick helper
from functools import lru_cache

@lru_cache
def get_settings() -> Settings:
    return Settings()
```

## 3. Validation Patterns (Pydantic v2)

- Inputs: extra="forbid", Strict* types, Annotated for constraints.
- Outputs: from_attributes=True so response_model serializes ORM cleanly.
- Use field_validator(..., mode="before") to normalize raw input.
- Use model_validator(mode="after") for cross-field rules.
- Avoid putting DB-heavy validations (unique checks) inside Pydantic validators — do them in service layer and raise well-defined domain exceptions.

### Example Rules
- username: normalize & lowercase in @field_validator.
- email: use EmailStr.
- due_date: reject past dates in @model_validator.

## 4. API Design

- Use versioned routers: /api/v1/....
- Use response_model on responses to ensure stable API surface and sensitive-field stripping.
- Return standard error format: `{ "detail": { "code": "string", "message": "string", "fields": {...}} }`.
- Use pagination for list endpoints. Prefer page,size or cursor-based for big sets.
- Document common validation errors in README and OpenAPI examples.

## 5. Security

- HTTPS termination at proxy (Nginx or cloud LB).
- JWT-based auth with proper expiration and refresh tokens if needed.
- Use strong secret management; rotate keys.
- Rate limit critical endpoints (login, token).
- Sanitize and validate all input.
- Use scopes/roles in tokens for authorization. Implement Depends that decodes token and raise HTTPException(403) for forbidden actions.

## 6. Database & ORM

- Prefer SQLAlchemy 2.0 async for async endpoints.
- Use Alembic for migrations.
- Keep DB schema normalized; add indexes for commonly filtered columns.
- Avoid N+1 queries (use selectinload/joinedload).
- Use DB-level uniqueness for critical constraints (email, project slug) and handle IntegrityError gracefully in services.

### Repository & Unit of Work Patterns

- **Repository Pattern**: Abstract data access logic in `app/db/repositories/`. Each entity has a repository extending `BaseRepository[T]` with common CRUD operations.
- **Unit of Work Pattern**: Use `UnitOfWork` to manage repositories and transactions. Services depend on `UnitOfWork` instead of direct `AsyncSession`.
- Benefits: Better testability, separation of concerns, centralized transaction management.
- Services call `uow.commit()` explicitly; `UnitOfWork` auto-rolls back on exceptions when used as context manager.

```python
# Services use UnitOfWork
async def create_project(uow: UnitOfWork, project_data: ProjectCreate, owner_id: int):
    db_project = await uow.projects.create(...)
    await uow.commit()
    return ProjectOut.model_validate(db_project)

# Routes inject UnitOfWork
@router.post("/")
async def create_project_endpoint(
    project_data: ProjectCreate,
    uow: UnitOfWork = Depends(get_unit_of_work)
) -> ProjectOut:
    return await create_project(uow, project_data, current_user.id)
```

## 7. Error Handling & Domain Exceptions

Define custom domain exceptions (e.g., EntityNotFound, PermissionDenied, ValidationError) and create a central exception handler to map to HTTP responses.

**DRY Principle**: Use reusable response utilities (`app/core/responses.py`) to avoid duplicating error response construction:
- `create_json_error_response()` for exception handlers
- `raise_http_exception()` for raising standardized HTTPExceptions in endpoints
- `create_paginated_response()` for consistent pagination responses

Log internal errors (stack traces) but return sanitized messages to clients.

```python
# app/core/exceptions.py
class EntityNotFound(Exception):
    def __init__(self, entity: str, identifier: str):
        self.entity = entity
        self.identifier = identifier

# Use response utilities (DRY)
from app.core.responses import create_json_error_response

@app.exception_handler(EntityNotFound)
async def handle_not_found(request, exc: EntityNotFound):
    return create_json_error_response(
        status_code=404,
        code="not_found",
        message=f"{exc.entity} not found"
    )
```

## 8. Observability

- Structured logging (JSON); include request id, user id, correlation id.
- Expose /metrics via starlette_exporter.
- Have /health endpoint (readiness & liveness).
- Add request/response logging middleware with size-limits and sampling for production.
- Integrate Sentry or a similar error-tracker for exceptions.

## 9. Testing Strategy

- Unit tests: services, validators, utility functions. Mock `UnitOfWork` and repositories instead of `AsyncSession`.
- Integration tests: DB-backed tests that run migrations on ephemeral DB.
- E2E tests: small, deterministic scenario(s) (see e2e-tests.md). Override `get_unit_of_work` dependency in `conftest.py`.
- Use pytest, pytest-asyncio or anyio with httpx.AsyncClient.
- Add CI job that runs all tests and fails on issues.

```python
# Unit test example - mock UnitOfWork
uow = AsyncMock(spec=UnitOfWork)
mock_repo = AsyncMock()
mock_repo.get_by_id = AsyncMock(return_value=mock_entity)
uow.projects = mock_repo
result = await get_project(uow, 1)
```

## 10. CI/CD

Provide GitHub Actions (or GitLab) pipeline:
- lint (ruff/flake8), format (black/isort), type-check (mypy), unit tests, integration tests, build docker image, push to registry.

Example job for tests:
```yaml
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v4
        with:
          python-version: "3.11"
      - run: pip install -r requirements.txt
      - run: pytest -q
```

Automate migrations and deploy with safe strategy (rolling or blue/green).

## 11. Docker & Deployment

- Use multi-stage Dockerfile; run as non-root user.
- Keep container ephemeral: write logs to stdout.
- Provide docker-compose.yml for local dev (app + sqlite or postgres + redis for cache).
- In production, deploy to ECS/EKS/Cloud Run/GKE with proper autoscaling and secrets management.

## 12. Performance & Scaling

- Use async endpoints for I/O heavy workloads.
- Tune worker counts (Gunicorn + Uvicorn workers) and use autoscaling at infra layer.
- Use Redis for caching repeated expensive computations.
- Offload heavy or long-running jobs to queue systems (Celery, RQ).

## 13. Coding Standards & Review Practices

- Adopt Black + isort + ruff. Enforce in pre-commit.
- Require PRs to have at least one review and pass CI.
- Follow DRY (Don't Repeat Yourself) and SOLID principles:
  - Extract common patterns into reusable utilities (error responses, pagination)
  - Single Responsibility: routers handle HTTP, services handle business logic, repositories handle data access
  - Dependency Inversion: depend on abstractions (`UnitOfWork`, not concrete `AsyncSession` or DB)
  - Repository pattern abstracts data access; Unit of Work manages transactions
- Add high-level ADRs for major architecture decisions (why Pydantic v2, why SQLite for dev, why JWT, etc).

## 14. Checklist (for repo README)

- [ ] Pydantic v2 used and documented
- [ ] extra="forbid" on input schemas
- [ ] DTO separation (Create/Update/Out)
- [ ] Alembic migrations present
- [ ] CI for lint/test/build
- [ ] Dockerfile + docker-compose for dev
- [ ] Health & metrics endpoints
- [ ] Structured logging + Sentry integration
- [ ] E2E tests (small suite)
- [ ] README with quickstart + architecture diagram

## 15. Small code snippets you can drop in

### get_unit_of_work dependency (async)

```python
# app/db/session.py
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from app.db.unit_of_work import UnitOfWork

engine = create_async_engine(settings.DATABASE_URL, ...)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

async def get_unit_of_work() -> AsyncGenerator[UnitOfWork, None]:
    async with AsyncSessionLocal() as session:
        async with UnitOfWork(session) as uow:
            yield uow
```

### logging middleware (simple)

```python
# app/core/logging_middleware.py
import time, logging
from fastapi import Request

logger = logging.getLogger("app")

@app.middleware("http")
async def request_logger(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    duration = time.time() - start
    logger.info(
        "request",
        extra={
            "path": request.url.path,
            "method": request.method,
            "status": response.status_code,
            "duration": duration
        }
    )
    return response
```

## Final Notes

This document is the single-source-of-truth for the project's engineering expectations. The goal of the repo is not to be huge — but to be opinionated, professional, and demonstrative: show that you can design sound APIs, enforce rigorous validation with Pydantic, and run production-grade services.

