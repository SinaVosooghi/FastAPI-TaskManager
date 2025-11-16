# app/services/auth_service.py
"""Authentication service for user registration and authentication."""
from typing import Optional
from app.db.unit_of_work import UnitOfWork
from app.models.user import User
from app.core.security import verify_password, get_password_hash, create_access_token
from app.core.exceptions import EntityNotFound, IntegrityError
from app.schemas.pydantic_models import UserCreate, UserOut
from app.core.constants.errors import ErrorMessage
from datetime import timedelta


async def register_user(uow: UnitOfWork, user_data: UserCreate) -> UserOut:
    """
    Register a new user.
    
    Args:
        uow: Unit of Work instance
        user_data: User registration data (username, email, password)
        
    Returns:
        UserOut: Created user data
        
    Raises:
        IntegrityError: If username or email already exists
    """
    # Check if username already exists
    existing_user = await uow.users.find_by_username(user_data.username)
    if existing_user:
        raise IntegrityError(ErrorMessage.USERNAME_EXISTS.format(username=user_data.username))
    
    # Check if email already exists
    existing_user = await uow.users.find_by_email(user_data.email)
    if existing_user:
        raise IntegrityError(ErrorMessage.EMAIL_EXISTS.format(email=user_data.email))
    
    # Create new user
    hashed_password = get_password_hash(user_data.password)
    db_user = await uow.users.create(
        username=user_data.username,
        email=user_data.email,
        hashed_password=hashed_password
    )
    
    await uow.commit()
    await uow.session.refresh(db_user)
    
    return UserOut.model_validate(db_user)


async def authenticate_user(uow: UnitOfWork, username: str, password: str) -> Optional[User]:
    """
    Authenticate a user by username/email and password.
    
    Args:
        uow: Unit of Work instance
        username: Username or email to authenticate with
        password: Plain text password
        
    Returns:
        Optional[User]: User entity if authentication succeeds, None otherwise
    """
    # Find user by username or email
    user = await uow.users.find_by_username_or_email(username)
    
    if not user:
        return None
    
    if not verify_password(password, str(user.hashed_password)):
        return None
    
    return user


async def get_user_by_id(uow: UnitOfWork, user_id: int) -> User:
    """
    Get a user by ID.
    
    Args:
        uow: Unit of Work instance
        user_id: ID of the user to retrieve
        
    Returns:
        User: The user entity
        
    Raises:
        EntityNotFound: If user with given ID doesn't exist
    """
    return await uow.users.get_by_id(user_id)

