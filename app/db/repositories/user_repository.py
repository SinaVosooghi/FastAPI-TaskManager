# app/db/repositories/user_repository.py
"""User repository for data access operations."""
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.repositories.base import BaseRepository
from app.models.user import User


class UserRepository(BaseRepository[User]):
    """Repository for User entity operations."""
    
    def __init__(self, session: AsyncSession):
        """Initialize user repository with database session."""
        super().__init__(session, User)
    
    async def find_by_username(self, username: str) -> Optional[User]:
        """
        Find user by username.
        
        Args:
            username: Username to search for (will be normalized)
            
        Returns:
            Optional[User]: User if found, None otherwise
        """
        normalized_username = username.strip().lower()
        result = await self.session.execute(
            select(User).where(User.username == normalized_username)
        )
        return result.scalar_one_or_none()
    
    async def find_by_email(self, email: str) -> Optional[User]:
        """
        Find user by email.
        
        Args:
            email: Email to search for (will be normalized)
            
        Returns:
            Optional[User]: User if found, None otherwise
        """
        normalized_email = email.strip().lower()
        result = await self.session.execute(
            select(User).where(User.email == normalized_email)
        )
        return result.scalar_one_or_none()
    
    async def find_by_username_or_email(self, identifier: str) -> Optional[User]:
        """
        Find user by username or email.
        
        Args:
            identifier: Username or email to search for (will be normalized)
            
        Returns:
            Optional[User]: User if found, None otherwise
        """
        normalized_input = identifier.strip().lower()
        result = await self.session.execute(
            select(User).where(
                (User.username == normalized_input) | (User.email == normalized_input)
            )
        )
        return result.scalar_one_or_none()

