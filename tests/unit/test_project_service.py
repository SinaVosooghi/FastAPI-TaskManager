# tests/unit/test_project_service.py
"""Unit tests for project service."""
import pytest
from unittest.mock import AsyncMock, MagicMock
from app.services.project_service import create_project, get_project, list_projects, check_project_access
from app.schemas.pydantic_models import ProjectCreate
from app.core.exceptions import EntityNotFound, PermissionDenied
from app.models.project import Project
from app.db.unit_of_work import UnitOfWork
from app.core.constants.entities import EntityName
from app.core.constants.errors import ErrorMessage


@pytest.mark.anyio
async def test_create_project_success():
    """Test successful project creation."""
    from datetime import datetime
    
    # Mock UnitOfWork
    uow = AsyncMock(spec=UnitOfWork)
    uow.commit = AsyncMock()
    uow.session = AsyncMock()
    
    # Mock project repository
    mock_project_repo = AsyncMock()
    created_project = Project(
        id=1,
        name="Test Project",
        description="Test description",
        owner_id=1,
        created_at=datetime.utcnow()
    )
    mock_project_repo.create = AsyncMock(return_value=created_project)
    uow.projects = mock_project_repo
    
    # Mock refresh
    async def mock_refresh(obj):
        pass
    uow.session.refresh = AsyncMock(side_effect=mock_refresh)
    
    project_data = ProjectCreate(name="Test Project", description="Test description")
    owner_id = 1
    
    result = await create_project(uow, project_data, owner_id)
    
    assert result.name == "Test Project"
    assert result.description == "Test description"
    assert result.owner_id == owner_id
    assert mock_project_repo.create.called
    assert uow.commit.called


@pytest.mark.anyio
async def test_get_project_success():
    """Test getting project by ID successfully."""
    # Mock UnitOfWork
    uow = AsyncMock(spec=UnitOfWork)
    
    mock_project = Project(
        id=1,
        name="Test Project",
        description="Test",
        owner_id=1
    )
    
    # Mock project repository
    mock_project_repo = AsyncMock()
    mock_project_repo.get_by_id = AsyncMock(return_value=mock_project)
    uow.projects = mock_project_repo
    
    project = await get_project(uow, 1)
    
    assert project.id == 1
    assert project.name == "Test Project"


@pytest.mark.anyio
async def test_get_project_not_found():
    """Test getting non-existent project raises EntityNotFound."""
    # Mock UnitOfWork
    uow = AsyncMock(spec=UnitOfWork)
    
    # Mock project repository
    mock_project_repo = AsyncMock()
    mock_project_repo.get_by_id = AsyncMock(side_effect=EntityNotFound(EntityName.PROJECT, "999"))
    uow.projects = mock_project_repo
    
    with pytest.raises(EntityNotFound, match=EntityName.PROJECT):
        await get_project(uow, 999)


@pytest.mark.anyio
async def test_list_projects_filtered_by_owner():
    """Test listing projects filters by owner."""
    from datetime import datetime
    
    # Mock UnitOfWork
    uow = AsyncMock(spec=UnitOfWork)
    
    projects = [
        Project(id=1, name="Project 1", description="", owner_id=1, created_at=datetime.utcnow()),
        Project(id=2, name="Project 2", description="", owner_id=1, created_at=datetime.utcnow()),
    ]
    
    # Mock project repository
    mock_project_repo = AsyncMock()
    mock_project_repo.list_by_owner = AsyncMock(return_value=projects)
    mock_project_repo.count_by_owner = AsyncMock(return_value=2)
    uow.projects = mock_project_repo
    
    result, total = await list_projects(uow, owner_id=1)
    
    assert len(result) == 2
    assert total == 2
    assert all(p.owner_id == 1 for p in result)


@pytest.mark.anyio
async def test_list_projects_pagination():
    """Test listing projects with pagination."""
    from datetime import datetime
    
    # Mock UnitOfWork
    uow = AsyncMock(spec=UnitOfWork)
    
    projects = [Project(id=i, name=f"Project {i}", description="", owner_id=1, created_at=datetime.utcnow()) for i in range(1, 6)]
    
    # Mock project repository
    mock_project_repo = AsyncMock()
    mock_project_repo.list_by_owner = AsyncMock(return_value=projects[2:5])  # Skip 2, limit 3
    mock_project_repo.count_by_owner = AsyncMock(return_value=5)
    uow.projects = mock_project_repo
    
    result, total = await list_projects(uow, owner_id=1, skip=2, limit=3)
    
    assert len(result) == 3
    assert total == 5


@pytest.mark.anyio
async def test_check_project_access_authorized():
    """Test project access check for authorized user."""
    # Mock UnitOfWork
    uow = AsyncMock(spec=UnitOfWork)
    
    mock_project = Project(
        id=1,
        name="Test Project",
        description="",
        owner_id=1
    )
    
    # Mock project repository
    mock_project_repo = AsyncMock()
    mock_project_repo.get_by_id = AsyncMock(return_value=mock_project)
    uow.projects = mock_project_repo
    
    project = await check_project_access(uow, project_id=1, user_id=1)
    
    assert project.id == 1
    assert project.owner_id == 1


@pytest.mark.anyio
async def test_check_project_access_unauthorized():
    """Test project access check for unauthorized user raises PermissionDenied."""
    # Mock UnitOfWork
    uow = AsyncMock(spec=UnitOfWork)
    
    # Mock project repository - project exists but belongs to different user
    mock_project = Project(
        id=1,
        name="Test Project",
        description="",
        owner_id=1  # Owned by user 1
    )
    mock_project_repo = AsyncMock()
    mock_project_repo.get_by_id = AsyncMock(return_value=mock_project)
    uow.projects = mock_project_repo
    
    with pytest.raises(PermissionDenied, match=ErrorMessage.NO_PROJECT_ACCESS):
        await check_project_access(uow, project_id=1, user_id=2)  # Different user
