# app/db/unit_of_work.py
"""Unit of Work pattern for transaction management."""
from typing import Optional, Any
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.repositories.user_repository import UserRepository
from app.db.repositories.project_repository import ProjectRepository
from app.db.repositories.task_repository import TaskRepository


class UnitOfWork:
    """
    Unit of Work manages repositories and transaction lifecycle.
    
    Ensures all repositories share the same database session and provides
    centralized commit/rollback functionality.
    """
    
    def __init__(self, session: AsyncSession):
        """
        Initialize UnitOfWork with database session.
        
        Args:
            session: Async database session
        """
        self.session = session
        self._users: Optional[UserRepository] = None
        self._projects: Optional[ProjectRepository] = None
        self._tasks: Optional[TaskRepository] = None
    
    @property
    def users(self) -> UserRepository:
        """Get user repository instance."""
        if self._users is None:
            self._users = UserRepository(self.session)
        return self._users
    
    @property
    def projects(self) -> ProjectRepository:
        """Get project repository instance."""
        if self._projects is None:
            self._projects = ProjectRepository(self.session)
        return self._projects
    
    @property
    def tasks(self) -> TaskRepository:
        """Get task repository instance."""
        if self._tasks is None:
            self._tasks = TaskRepository(self.session)
        return self._tasks
    
    async def commit(self) -> None:
        """Commit the current transaction."""
        await self.session.commit()
    
    async def rollback(self) -> None:
        """Rollback the current transaction."""
        await self.session.rollback()
    
    async def __aenter__(self) -> "UnitOfWork":
        """Async context manager entry."""
        return self
    
    async def __aexit__(
        self, 
        exc_type: Optional[type[BaseException]], 
        exc_val: Optional[BaseException], 
        exc_tb: Optional[Any]
    ) -> None:
        """
        Async context manager exit.
        
        Automatically commits on success or rolls back on exception.
        Note: Does not close session - that's managed by the dependency generator.
        """
        if exc_type is not None:
            await self.rollback()
        else:
            await self.commit()



