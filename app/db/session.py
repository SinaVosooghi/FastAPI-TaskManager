# app/db/session.py
"""Database session management."""
from collections.abc import AsyncGenerator
from typing import Dict, Any, TYPE_CHECKING
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from app.core.config import get_settings
from app.core.constants.database import Database

if TYPE_CHECKING:
    from app.db.unit_of_work import UnitOfWork

settings = get_settings()

# SQLite doesn't support pool_size/max_overflow, so conditionally set them
engine_kwargs: Dict[str, Any] = {
    Database.ENGINE_KWARG_FUTURE: True,
    Database.ENGINE_KWARG_ECHO: settings.DEBUG,
}

# Only add pool settings for non-SQLite databases
if not settings.DATABASE_URL.startswith(Database.SQLITE_PREFIX):
    engine_kwargs.update({
        Database.ENGINE_KWARG_POOL_SIZE: Database.DEFAULT_POOL_SIZE,
        Database.ENGINE_KWARG_MAX_OVERFLOW: Database.DEFAULT_MAX_OVERFLOW
    })

engine = create_async_engine(
    settings.DATABASE_URL,
    **engine_kwargs
)

AsyncSessionLocal: sessionmaker[AsyncSession] = sessionmaker(  # type: ignore[call-overload,type-var]
    engine, class_=AsyncSession, expire_on_commit=False
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency for getting database session."""
    async with AsyncSessionLocal() as session:
        yield session


async def get_unit_of_work() -> AsyncGenerator["UnitOfWork", None]:
    """
    Dependency for getting UnitOfWork instance.
    
    Yields:
        UnitOfWork: Unit of Work instance with active session
    """
    from app.db.unit_of_work import UnitOfWork
    
    async with AsyncSessionLocal() as session:
        async with UnitOfWork(session) as uow:
            yield uow
        # Session is closed automatically by context manager

