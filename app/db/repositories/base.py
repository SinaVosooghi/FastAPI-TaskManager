# app/db/repositories/base.py
"""Base repository with common CRUD operations."""
from abc import ABC, abstractmethod
from typing import Generic, TypeVar, Optional, List, Type, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from app.db.base import Base
from app.core.exceptions import EntityNotFound
from app.core.constants.entities import EntityName

T = TypeVar("T", bound=Base)


class BaseRepository(ABC, Generic[T]):
    """Abstract base repository providing common CRUD operations."""
    
    def __init__(self, session: AsyncSession, model: Type[T]):
        """
        Initialize repository with database session and model class.
        
        Args:
            session: Async database session
            model: SQLAlchemy model class
        """
        self.session = session
        self.model = model
    
    async def get_by_id(self, entity_id: int) -> T:
        """
        Get entity by ID.
        
        Args:
            entity_id: ID of the entity to retrieve
            
        Returns:
            T: The entity instance
            
        Raises:
            EntityNotFound: If entity with given ID doesn't exist
        """
        result = await self.session.execute(
            select(self.model).where(self.model.id == entity_id)
        )
        entity = result.scalar_one_or_none()
        
        if not entity:
            entity_name = self.model.__name__
            raise EntityNotFound(entity_name, str(entity_id))
        
        return entity  # type: ignore[no-any-return]
    
    async def create(self, **kwargs: Any) -> T:
        """
        Create a new entity.
        
        Args:
            **kwargs: Entity attributes
            
        Returns:
            T: Created entity instance
        """
        entity = self.model(**kwargs)
        self.session.add(entity)
        await self.session.flush()
        await self.session.refresh(entity)
        return entity  # type: ignore[no-any-return]
    
    async def update(self, entity: T, **kwargs: Any) -> T:
        """
        Update an existing entity.
        
        Args:
            entity: Entity instance to update
            **kwargs: Attributes to update
            
        Returns:
            T: Updated entity instance
        """
        for key, value in kwargs.items():
            if hasattr(entity, key) and value is not None:
                setattr(entity, key, value)
        
        await self.session.flush()
        await self.session.refresh(entity)
        return entity
    
    async def delete(self, entity: T) -> None:
        """
        Delete an entity.
        
        Args:
            entity: Entity instance to delete
        """
        await self.session.delete(entity)
        await self.session.flush()
    
    async def list(
        self,
        skip: int = 0,
        limit: int = 100,
        **filters: Any
    ) -> List[T]:
        """
        List entities with optional filtering and pagination.
        
        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            **filters: Filter criteria (e.g., owner_id=123)
            
        Returns:
            List[T]: List of entity instances
        """
        query = select(self.model)
        
        # Apply filters
        for key, value in filters.items():
            if hasattr(self.model, key):
                query = query.where(getattr(self.model, key) == value)
        
        query = query.offset(skip).limit(limit)
        
        result = await self.session.execute(query)
        return list(result.scalars().all())
    
    async def count(self, **filters: Any) -> int:
        """
        Count entities matching filters.
        
        Args:
            **filters: Filter criteria
            
        Returns:
            int: Number of matching entities
        """
        query = select(func.count(self.model.id))
        
        # Apply filters
        for key, value in filters.items():
            if hasattr(self.model, key):
                query = query.where(getattr(self.model, key) == value)
        
        result = await self.session.execute(query)
        return result.scalar_one()

