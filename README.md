# FastAPI Test Project

A production-ready FastAPI application demonstrating best practices with Pydantic v2, SQLAlchemy 2.0, JWT authentication, and comprehensive testing.

## Features

- **FastAPI** with async/await support
- **Pydantic v2** for data validation and settings management
- **SQLAlchemy 2.0** with async ORM
- **Repository Pattern** for data access abstraction
- **Unit of Work Pattern** for transaction management
- **JWT Authentication** with secure token handling
- **Role-Based Access Control (RBAC)** basics
- **Comprehensive Testing**: Unit tests, integration tests, E2E tests
- **Structured Logging** with request correlation (X-Request-ID)
- **Standardized Error Responses** with consistent format
- **Pagination** with metadata (total, page, size)
- **Docker Support** for containerized deployment
- **Alembic** for database migrations
- **Type Safety** with Pydantic and type hints

## Project Structure

```
.
├── app/
│   ├── api/
│   │   └── v1/          # Versioned API routers
│   │       ├── users.py
│   │       ├── projects.py
│   │       └── tasks.py
│   ├── core/            # Core functionality
│   │   ├── config.py     # Settings management
│   │   ├── constants/    # Organized constant definitions
│   │   │   ├── api.py
│   │   │   ├── config.py
│   │   │   ├── database.py
│   │   │   ├── entities.py
│   │   │   ├── errors.py
│   │   │   ├── http.py
│   │   │   ├── logging.py
│   │   │   ├── messages.py
│   │   │   ├── response.py
│   │   │   ├── security.py
│   │   │   └── status.py
│   │   ├── security.py  # JWT & password hashing
│   │   ├── exceptions.py # Custom exceptions
│   │   ├── responses.py  # Reusable response utilities
│   │   └── logging_middleware.py
│   ├── db/              # Database setup
│   │   ├── base.py
│   │   ├── session.py
│   │   ├── unit_of_work.py
│   │   └── repositories/ # Data access layer
│   │       ├── base.py
│   │       ├── user_repository.py
│   │       ├── project_repository.py
│   │       └── task_repository.py
│   ├── models/           # SQLAlchemy ORM models
│   │   ├── user.py
│   │   ├── project.py
│   │   └── task.py
│   ├── schemas/          # Pydantic models
│   │   └── pydantic_models.py
│   ├── services/         # Business logic
│   │   ├── auth_service.py
│   │   ├── project_service.py
│   │   └── task_service.py
│   └── main.py          # FastAPI app entry point
├── tests/
│   ├── unit/            # Unit tests
│   ├── integration/     # Integration tests
│   ├── e2e/             # End-to-end tests
│   ├── conftest.py      # Pytest fixtures
│   └── conftest_docker.py # Docker-based test fixtures
├── docs/                 # Documentation
│   ├── best-practices.md
│   └── e2e-tests.md
├── scripts/              # Utility scripts
│   ├── clean_db.py
│   └── test_docker.sh
├── alembic/             # Database migrations
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
├── requirements.txt
└── requirements-dev.txt
```

## Quick Start

### Prerequisites

- Python 3.10+
- pip (21.3+ recommended for editable installs)
- (Optional) Docker and Docker Compose

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd FastAPI-Test
   ```

2. **Create a virtual environment**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   # Upgrade pip first (recommended)
   pip install --upgrade pip
   
   # Install runtime dependencies
   pip install -r requirements.txt
   
   # For development, also install dev dependencies:
   pip install -r requirements-dev.txt
   
   # Or use editable install (requires pip >= 21.3):
   pip install -e ".[dev]"
   ```

4. **Set up environment variables**
   ```bash
   cp .env.example .env  # If available
   # Or create .env with:
   # DATABASE_URL=sqlite+aiosqlite:///./test.db
   # JWT_SECRET=your-secret-key-here
   # DEBUG=True
   ```

5. **Run database migrations**
   ```bash
   alembic upgrade head
   ```

6. **Start the development server**
   ```bash
   uvicorn app.main:app --reload
   ```

The API will be available at `http://localhost:8000`

- API Documentation: `http://localhost:8000/docs`
- Alternative docs: `http://localhost:8000/redoc`

## Docker

### Using Docker Compose

```bash
docker-compose up -d
```

### Using Docker directly

```bash
docker build -t fastapi-test .
docker run -p 8000:8000 --env-file .env fastapi-test
```

## Testing

### Run all tests

```bash
pytest
```

### Run unit tests only

```bash
pytest tests/unit/
```

### Run integration tests only

```bash
pytest tests/integration/
```

### Run E2E tests only

```bash
pytest tests/e2e/
```

### Run with coverage

```bash
pytest --cov=app --cov-report=html
```

## API Endpoints

### Authentication

- `POST /api/v1/auth/register` - Register a new user
- `POST /api/v1/auth/token` - Login and get JWT token

### Projects

- `POST /api/v1/projects/` - Create a new project (requires auth)
- `GET /api/v1/projects/` - List user's projects with pagination (requires auth)
- `GET /api/v1/projects/{id}` - Get project details (requires auth)

### Tasks

- `POST /api/v1/projects/{project_id}/tasks/` - Create a task (requires auth)
- `GET /api/v1/projects/{project_id}/tasks/` - List tasks with pagination (requires auth)
- `GET /api/v1/projects/{project_id}/tasks/{task_id}` - Get task details (requires auth)
- `PATCH /api/v1/projects/{project_id}/tasks/{task_id}` - Update task (requires auth)

### Health

- `GET /health` - Health check endpoint

## API Response Formats

### Pagination

List endpoints return paginated responses:

```json
{
  "items": [...],
  "meta": {
    "total": 10,
    "page": 1,
    "size": 10
  }
}
```

### Error Responses

All errors follow a standardized format:

```json
{
  "detail": {
    "code": "error_code",
    "message": "Human-readable message",
    "fields": {}
  }
}
```

### Request Tracing

All responses include `X-Request-ID` header for request correlation.

## Validation Rules

### User Registration

- Username: 3-30 characters, normalized (lowercase, trimmed)
- Email: Valid email format
- Password: Minimum 8 characters
- Extra fields are rejected (`extra="forbid"`)

### Task Creation

- Title: 3-200 characters, trimmed
- Priority: 1-5 (default: 3)
- Status: `draft`, `active`, or `done` (default: `draft`)
- **Business Rules**:
  - Active tasks require an `assignee_id`
  - `due_date` cannot be in the past
- Extra fields are rejected (`extra="forbid"`)

### Project Creation

- Name: 3-120 characters
- Description: Optional
- Extra fields are rejected (`extra="forbid"`)

## Development Tools

### Code Formatting

```bash
black app/ tests/
isort app/ tests/
```

### Linting

```bash
ruff check app/ tests/
```

### Type Checking

```bash
mypy app/
```

### Pre-commit Hooks

```bash
pre-commit install
pre-commit run --all-files
```

## CI/CD

The project includes GitHub Actions workflows for:

- Linting and formatting checks
- Type checking with mypy
- Unit tests
- Integration tests
- E2E tests
- Docker image building

See `.github/workflows/` for details.

## Architecture Decisions

- **Pydantic v2**: Modern validation with better performance and type safety
- **SQLAlchemy 2.0**: Async-first ORM for better concurrency
- **Repository Pattern**: Data access abstraction for testability and maintainability
- **Unit of Work Pattern**: Transaction management and consistency
- **JWT Authentication**: Stateless, scalable authentication
- **Service Layer Pattern**: Business logic separated from API routes
- **DTO Pattern**: Separate Create/Update/Out models for clear API contracts
- **Strict Validation**: `extra="forbid"` on all input models
- **Custom Exceptions**: Domain-specific exceptions with proper HTTP mapping
- **Organized Constants**: Centralized constant definitions for maintainability
- **DRY & SOLID**: Reusable response utilities, single responsibility, dependency inversion

## Documentation

- [Best Practices](docs/best-practices.md) - Project-specific best practices and patterns
- [E2E Tests](docs/e2e-tests.md) - End-to-end testing strategy and examples

## License

[Add your license here]

## Contributing

[Add contributing guidelines here]
