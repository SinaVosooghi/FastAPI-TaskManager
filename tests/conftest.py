# tests/conftest.py
"""Pytest configuration and fixtures.

Supports two modes:
1. In-memory testing (default): Uses ASGI transport with in-memory database
2. Dockerized testing: Set TEST_BASE_URL env var to test against external app
   Example: TEST_BASE_URL=http://localhost:8000 pytest tests/e2e/
"""
import os
import pytest
from httpx import AsyncClient

# Check if we're testing against a dockerized/external app
TEST_BASE_URL = os.getenv("TEST_BASE_URL")

if TEST_BASE_URL:
    # Dockerized testing mode - use external HTTP client
    import subprocess
    import os
    
    @pytest.fixture(scope="function", autouse=True)
    async def clean_database():
        """Clean database before each test when running against dockerized app."""
        # Use the cleanup script to delete all data from tables
        script_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "scripts", "clean_db.py")
        try:
            subprocess.run(
                ["docker-compose", "exec", "-T", "app", "python", "/app/scripts/clean_db.py"],
                check=False,
                capture_output=True,
                timeout=5
            )
        except (subprocess.TimeoutExpired, Exception):
            # If cleaning fails, continue anyway - tests will handle conflicts
            pass
        yield
    
    @pytest.fixture
    async def client():
        """Create a test client that connects to dockerized app."""
        async with AsyncClient(base_url=TEST_BASE_URL, timeout=30.0) as ac:
            yield ac
else:
    # In-memory testing mode - use ASGI transport
    from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
    from sqlalchemy.pool import StaticPool
    from httpx import ASGITransport
    from asgi_lifespan import LifespanManager

    # Set test environment variables BEFORE any app imports
    os.environ["JWT_SECRET"] = "test-secret-key-for-testing-min-32-characters-long"
    os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"

    # Clear settings cache to pick up new env vars
    from app.core.config import get_settings
    get_settings.cache_clear()

    from app.main import app
    from app.db.base import Base
    from app.db.session import get_db, get_unit_of_work
    from app.db.unit_of_work import UnitOfWork
    from app.models import User, Project, Task  # Import models to register them with Base

    # Test database URL (in-memory SQLite)
    TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

    @pytest.fixture(scope="function")
    async def test_db():
        """Create a test database session."""
        engine = create_async_engine(
            TEST_DATABASE_URL,
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        
        async_session_maker = async_sessionmaker(
            engine, class_=AsyncSession, expire_on_commit=False
        )
        
        async with async_session_maker() as session:
            yield session
            await session.rollback()  # Rollback any uncommitted transactions
        
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
        
        await engine.dispose()

    @pytest.fixture
    async def client(test_db: AsyncSession):
        """Create a test client using in-memory ASGI transport."""
        async def override_get_db():
            yield test_db
        
        async def override_get_unit_of_work():
            async with UnitOfWork(test_db) as uow:
                yield uow
        
        app.dependency_overrides[get_db] = override_get_db
        app.dependency_overrides[get_unit_of_work] = override_get_unit_of_work
        
        async with LifespanManager(app):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
                yield ac
        
        app.dependency_overrides.clear()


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

