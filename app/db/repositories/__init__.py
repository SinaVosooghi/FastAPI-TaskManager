# app/db/repositories/__init__.py
"""Repository pattern implementations for data access abstraction."""
from app.db.repositories.base import BaseRepository
from app.db.repositories.user_repository import UserRepository
from app.db.repositories.project_repository import ProjectRepository
from app.db.repositories.task_repository import TaskRepository

__all__ = [
    "BaseRepository",
    "UserRepository",
    "ProjectRepository",
    "TaskRepository",
]

