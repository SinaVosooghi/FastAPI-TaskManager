# app/db/repositories/project_repository.py
"""Project repository for data access operations."""
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.repositories.base import BaseRepository
from app.models.project import Project
from app.core.exceptions import EntityNotFound
from app.core.constants.entities import EntityName


class ProjectRepository(BaseRepository[Project]):
    """Repository for Project entity operations."""
    
    def __init__(self, session: AsyncSession):
        """Initialize project repository with database session."""
        super().__init__(session, Project)
    
    async def find_by_owner(self, owner_id: int, project_id: int) -> Project:
        """
        Find project by ID that belongs to a specific owner.
        
        Args:
            owner_id: ID of the project owner
            project_id: ID of the project to retrieve
            
        Returns:
            Project: The project entity
            
        Raises:
            EntityNotFound: If project doesn't exist or doesn't belong to owner
        """
        project = await self.get_by_id(project_id)
        if project.owner_id != owner_id:
            raise EntityNotFound(EntityName.PROJECT, str(project_id))
        return project
    
    async def list_by_owner(
        self,
        owner_id: int,
        skip: int = 0,
        limit: int = 100
    ) -> List[Project]:
        """
        List projects owned by a specific user with pagination.
        
        Args:
            owner_id: ID of the project owner
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            List[Project]: List of project entities
        """
        return await self.list(skip=skip, limit=limit, owner_id=owner_id)
    
    async def count_by_owner(self, owner_id: int) -> int:
        """
        Count projects owned by a specific user.
        
        Args:
            owner_id: ID of the project owner
            
        Returns:
            int: Number of projects owned by user
        """
        return await self.count(owner_id=owner_id)

