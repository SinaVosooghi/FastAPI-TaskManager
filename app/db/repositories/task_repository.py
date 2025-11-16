# app/db/repositories/task_repository.py
"""Task repository for data access operations."""
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.repositories.base import BaseRepository
from app.models.task import Task
from app.core.exceptions import EntityNotFound
from app.core.constants.entities import EntityName


class TaskRepository(BaseRepository[Task]):
    """Repository for Task entity operations."""
    
    def __init__(self, session: AsyncSession):
        """Initialize task repository with database session."""
        super().__init__(session, Task)
    
    async def find_by_project(self, project_id: int, task_id: int) -> Task:
        """
        Find task by ID that belongs to a specific project.
        
        Args:
            project_id: ID of the project
            task_id: ID of the task to retrieve
            
        Returns:
            Task: The task entity
            
        Raises:
            EntityNotFound: If task doesn't exist or doesn't belong to project
        """
        task = await self.get_by_id(task_id)
        if task.project_id != project_id:
            raise EntityNotFound(EntityName.TASK, str(task_id))
        return task
    
    async def list_by_project(
        self,
        project_id: int,
        skip: int = 0,
        limit: int = 100
    ) -> List[Task]:
        """
        List tasks belonging to a specific project with pagination.
        
        Args:
            project_id: ID of the project
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            List[Task]: List of task entities
        """
        return await self.list(skip=skip, limit=limit, project_id=project_id)
    
    async def count_by_project(self, project_id: int) -> int:
        """
        Count tasks belonging to a specific project.
        
        Args:
            project_id: ID of the project
            
        Returns:
            int: Number of tasks in project
        """
        return await self.count(project_id=project_id)

