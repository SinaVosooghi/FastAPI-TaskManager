# tests/unit/test_auth_service.py
"""Unit tests for authentication service."""
import pytest
from unittest.mock import AsyncMock, MagicMock
from app.services.auth_service import register_user, authenticate_user, get_user_by_id
from app.schemas.pydantic_models import UserCreate
from app.core.exceptions import EntityNotFound, IntegrityError
from app.models.user import User
from app.db.unit_of_work import UnitOfWork
from app.core.constants.entities import EntityName
from app.core.constants.errors import ErrorMessage


@pytest.mark.anyio
async def test_register_user_success():
    """Test successful user registration."""
    from datetime import datetime
    
    # Mock UnitOfWork
    uow = AsyncMock(spec=UnitOfWork)
    uow.commit = AsyncMock()
    uow.session = AsyncMock()
    
    # Mock user repository
    mock_user_repo = AsyncMock()
    mock_user_repo.find_by_username = AsyncMock(return_value=None)
    mock_user_repo.find_by_email = AsyncMock(return_value=None)
    
    # Mock created user
    created_user = User(
        id=1,
        username="testuser",
        email="test@example.com",
        hashed_password="hashed",
        created_at=datetime.utcnow()
    )
    mock_user_repo.create = AsyncMock(return_value=created_user)
    uow.users = mock_user_repo
    
    # Mock refresh
    async def mock_refresh(obj):
        pass
    uow.session.refresh = AsyncMock(side_effect=mock_refresh)
    
    user_data = UserCreate(
        username="testuser",
        email="test@example.com",
        password="TestPass123!"
    )
    
    result = await register_user(uow, user_data)
    
    assert result.username == "testuser"
    assert result.email == "test@example.com"
    assert mock_user_repo.create.called
    assert uow.commit.called


@pytest.mark.anyio
async def test_register_user_duplicate_username():
    """Test registration with duplicate username raises IntegrityError."""
    # Mock UnitOfWork
    uow = AsyncMock(spec=UnitOfWork)
    
    # Mock user repository with existing user
    existing_user = User(id=1, username="testuser", email="other@example.com", hashed_password="hash")
    mock_user_repo = AsyncMock()
    mock_user_repo.find_by_username = AsyncMock(return_value=existing_user)
    uow.users = mock_user_repo
    
    user_data = UserCreate(
        username="testuser",
        email="test@example.com",
        password="TestPass123!"
    )
    
    with pytest.raises(IntegrityError, match=ErrorMessage.USERNAME_EXISTS.format(username="testuser")):
        await register_user(uow, user_data)


@pytest.mark.anyio
async def test_register_user_duplicate_email():
    """Test registration with duplicate email raises IntegrityError."""
    # Mock UnitOfWork
    uow = AsyncMock(spec=UnitOfWork)
    
    # Mock user repository - username check passes, email check fails
    existing_user = User(id=1, username="other", email="test@example.com", hashed_password="hash")
    mock_user_repo = AsyncMock()
    mock_user_repo.find_by_username = AsyncMock(return_value=None)
    mock_user_repo.find_by_email = AsyncMock(return_value=existing_user)
    uow.users = mock_user_repo
    
    user_data = UserCreate(
        username="testuser",
        email="test@example.com",
        password="TestPass123!"
    )
    
    with pytest.raises(IntegrityError, match=ErrorMessage.EMAIL_EXISTS.format(email="test@example.com")):
        await register_user(uow, user_data)


@pytest.mark.anyio
async def test_authenticate_user_success():
    """Test successful user authentication."""
    # Mock UnitOfWork
    uow = AsyncMock(spec=UnitOfWork)
    
    # Mock user with hashed password
    from app.core.security import get_password_hash
    password = "TestPass123!"
    hashed = get_password_hash(password)
    
    mock_user = User(
        id=1,
        username="testuser",
        email="test@example.com",
        hashed_password=hashed
    )
    
    # Mock user repository
    mock_user_repo = AsyncMock()
    mock_user_repo.find_by_username_or_email = AsyncMock(return_value=mock_user)
    uow.users = mock_user_repo
    
    user = await authenticate_user(uow, "testuser", password)
    
    assert user is not None
    assert user.username == "testuser"
    assert user.id == 1


@pytest.mark.anyio
async def test_authenticate_user_wrong_password():
    """Test authentication with wrong password returns None."""
    # Mock UnitOfWork
    uow = AsyncMock(spec=UnitOfWork)
    
    from app.core.security import get_password_hash
    hashed = get_password_hash("CorrectPass123!")
    
    mock_user = User(
        id=1,
        username="testuser",
        email="test@example.com",
        hashed_password=hashed
    )
    
    # Mock user repository
    mock_user_repo = AsyncMock()
    mock_user_repo.find_by_username_or_email = AsyncMock(return_value=mock_user)
    uow.users = mock_user_repo
    
    user = await authenticate_user(uow, "testuser", "WrongPassword!")
    
    assert user is None


@pytest.mark.anyio
async def test_authenticate_user_not_found():
    """Test authentication with non-existent user returns None."""
    # Mock UnitOfWork
    uow = AsyncMock(spec=UnitOfWork)
    
    # Mock user repository
    mock_user_repo = AsyncMock()
    mock_user_repo.find_by_username_or_email = AsyncMock(return_value=None)
    uow.users = mock_user_repo
    
    user = await authenticate_user(uow, "nonexistent", "password")
    
    assert user is None


@pytest.mark.anyio
async def test_authenticate_user_username_normalization():
    """Test that username is normalized (lowercase, stripped) during authentication."""
    # Mock UnitOfWork
    uow = AsyncMock(spec=UnitOfWork)
    
    from app.core.security import get_password_hash
    password = "TestPass123!"
    hashed = get_password_hash(password)
    
    # User stored with lowercase username
    mock_user = User(
        id=1,
        username="testuser",  # lowercase
        email="test@example.com",
        hashed_password=hashed
    )
    
    # Mock user repository
    mock_user_repo = AsyncMock()
    mock_user_repo.find_by_username_or_email = AsyncMock(return_value=mock_user)
    uow.users = mock_user_repo
    
    # Try authenticating with uppercase and spaces
    user = await authenticate_user(uow, "  TESTUSER  ", password)
    
    assert user is not None
    assert user.username == "testuser"


@pytest.mark.anyio
async def test_get_user_by_id_success():
    """Test getting user by ID successfully."""
    # Mock UnitOfWork
    uow = AsyncMock(spec=UnitOfWork)
    
    mock_user = User(
        id=1,
        username="testuser",
        email="test@example.com",
        hashed_password="hash"
    )
    
    # Mock user repository
    mock_user_repo = AsyncMock()
    mock_user_repo.get_by_id = AsyncMock(return_value=mock_user)
    uow.users = mock_user_repo
    
    user = await get_user_by_id(uow, 1)
    
    assert user.id == 1
    assert user.username == "testuser"


@pytest.mark.anyio
async def test_get_user_by_id_not_found():
    """Test getting non-existent user raises EntityNotFound."""
    # Mock UnitOfWork
    uow = AsyncMock(spec=UnitOfWork)
    
    # Mock user repository
    mock_user_repo = AsyncMock()
    from app.core.exceptions import EntityNotFound
    mock_user_repo.get_by_id = AsyncMock(side_effect=EntityNotFound(EntityName.USER, "999"))
    uow.users = mock_user_repo
    
    with pytest.raises(EntityNotFound, match=EntityName.USER):
        await get_user_by_id(uow, 999)

