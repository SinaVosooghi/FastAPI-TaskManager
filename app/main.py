# app/main.py
"""FastAPI application entry point."""
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import get_settings
from app.core.exceptions import setup_exception_handlers
from app.core.logging_middleware import RequestIDMiddleware, request_logger_middleware
from app.api.v1 import users, projects, tasks
from app.core.constants import ApiRoute, HealthStatus, Message, ResponseKey, Middleware, CORS
from app.core.constants.database import Database

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Lifespan context manager for startup and shutdown events."""
    # Startup
    print(Message.STARTING_APP.format(project_name=settings.PROJECT_NAME, version=settings.VERSION))
    # Here you could initialize database connections, load caches, etc.
    yield
    # Shutdown
    print(Message.SHUTTING_DOWN_APP.format(project_name=settings.PROJECT_NAME))


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    debug=settings.DEBUG,
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=[CORS.ALLOW_ALL],
    allow_headers=[CORS.ALLOW_ALL],
)

# Request ID middleware (must be first)
app.add_middleware(RequestIDMiddleware)

# Logging middleware
app.middleware(Middleware.HTTP)(request_logger_middleware)

# Exception handlers
setup_exception_handlers(app)

# Include routers
app.include_router(users.router, prefix=ApiRoute.PREFIX)
app.include_router(projects.router, prefix=ApiRoute.PREFIX)
app.include_router(tasks.router, prefix=ApiRoute.PREFIX)


@app.get(ApiRoute.HEALTH)
async def health_check() -> dict[str, Any]:
    """
    Health check endpoint for readiness and liveness probes.
    
    Returns:
        dict: Health status with service information and database connectivity
    """
    from sqlalchemy import text
    from app.db.session import AsyncSessionLocal
    
    db_status: str = HealthStatus.HEALTHY
    try:
        async with AsyncSessionLocal() as session:
            # Simple query to test database connectivity
            await session.execute(text(Database.SQL_SELECT_1))
    except Exception:
        db_status = HealthStatus.UNHEALTHY
    
    overall_status: str = HealthStatus.HEALTHY if db_status == HealthStatus.HEALTHY else HealthStatus.DEGRADED
    
    return {
        ResponseKey.STATUS: overall_status,
        ResponseKey.SERVICE: settings.PROJECT_NAME,
        ResponseKey.VERSION: settings.VERSION,
        ResponseKey.DATABASE: db_status
    }


@app.get(ApiRoute.ROOT)
async def root() -> dict[str, Any]:
    """Root endpoint."""
    return {
        ResponseKey.MESSAGE: Message.WELCOME_MESSAGE.format(project_name=settings.PROJECT_NAME),
        ResponseKey.VERSION: settings.VERSION,
        ResponseKey.DOCS: ApiRoute.DOCS
    }

