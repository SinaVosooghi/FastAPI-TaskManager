# tests/unit/test_task_service.py
"""Unit tests for task service."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import date, timedelta
from app.services.task_service import create_task, get_task, list_tasks, update_task
from app.schemas.pydantic_models import TaskCreate, TaskUpdate
from app.core.exceptions import EntityNotFound, ValidationError
from app.models.task import Task, TaskStatus
from app.models.project import Project
from app.db.unit_of_work import UnitOfWork
from app.core.constants.entities import EntityName
from app.core.constants.status import TaskStatusValue
from app.core.constants.errors import ErrorMessage


@pytest.mark.anyio
async def test_create_task_success():
    """Test successful task creation."""
    from datetime import datetime
    
    # Mock UnitOfWork
    uow = AsyncMock(spec=UnitOfWork)
    uow.commit = AsyncMock()
    uow.session = AsyncMock()
    
    # Mock check_project_access
    mock_project = Project(id=1, name="Test", description="", owner_id=1)
    with patch("app.services.task_service.check_project_access", new_callable=AsyncMock) as mock_check:
        mock_check.return_value = mock_project
        
        # Mock task repository
        mock_task_repo = AsyncMock()
        created_task = Task(
            id=1,
            title="Test Task",
            description="Test",
            priority=3,
            status=TaskStatus.DRAFT,
            project_id=1,
            created_at=datetime.utcnow()
        )
        mock_task_repo.create = AsyncMock(return_value=created_task)
        uow.tasks = mock_task_repo
        
        # Mock refresh
        async def mock_refresh(obj):
            pass
        uow.session.refresh = AsyncMock(side_effect=mock_refresh)
        
        task_data = TaskCreate(
            title="Test Task",
            description="Test",
            priority=3,
            status=TaskStatusValue.DRAFT,
            due_date=date.today() + timedelta(days=7)
        )
        
        result = await create_task(uow, task_data, project_id=1, user_id=1)
        
        assert result.title == "Test Task"
        assert result.status == TaskStatusValue.DRAFT
        assert mock_task_repo.create.called
        assert uow.commit.called


# Note: Tests for active task without assignee and past due_date validation
# are covered in test_pydantic_validators.py since Pydantic validation
# happens before the service layer is called


@pytest.mark.anyio
async def test_get_task_success():
    """Test getting task by ID successfully."""
    # Mock UnitOfWork
    uow = AsyncMock(spec=UnitOfWork)
    
    mock_task = Task(
        id=1,
        title="Test Task",
        description="",
        priority=3,
        status=TaskStatus.DRAFT,
        project_id=1
    )
    
    # Mock task repository
    mock_task_repo = AsyncMock()
    mock_task_repo.get_by_id = AsyncMock(return_value=mock_task)
    uow.tasks = mock_task_repo
    
    task = await get_task(uow, 1)
    
    assert task.id == 1
    assert task.title == "Test Task"


@pytest.mark.anyio
async def test_get_task_not_found():
    """Test getting non-existent task raises EntityNotFound."""
    # Mock UnitOfWork
    uow = AsyncMock(spec=UnitOfWork)
    
    # Mock task repository
    mock_task_repo = AsyncMock()
    mock_task_repo.get_by_id = AsyncMock(side_effect=EntityNotFound(EntityName.TASK, "999"))
    uow.tasks = mock_task_repo
    
    with pytest.raises(EntityNotFound, match=EntityName.TASK):
        await get_task(uow, 999)


@pytest.mark.anyio
async def test_list_tasks_filtered_by_project():
    """Test listing tasks filters by project."""
    from datetime import datetime
    
    # Mock UnitOfWork
    uow = AsyncMock(spec=UnitOfWork)
    
    tasks = [
        Task(id=1, title="Task 1", priority=3, status=TaskStatus.DRAFT, project_id=1, created_at=datetime.utcnow()),
        Task(id=2, title="Task 2", priority=3, status=TaskStatus.ACTIVE, project_id=1, created_at=datetime.utcnow()),
    ]
    
    mock_project = Project(id=1, name="Test", description="", owner_id=1)
    with patch("app.services.task_service.check_project_access", new_callable=AsyncMock) as mock_check:
        mock_check.return_value = mock_project
        
        # Mock task repository
        mock_task_repo = AsyncMock()
        mock_task_repo.list_by_project = AsyncMock(return_value=tasks)
        mock_task_repo.count_by_project = AsyncMock(return_value=2)
        uow.tasks = mock_task_repo
        
        result, total = await list_tasks(uow, project_id=1, user_id=1)
        
        assert len(result) == 2
        assert total == 2
        assert all(t.project_id == 1 for t in result)


@pytest.mark.anyio
async def test_update_task_partial_update():
    """Test updating task with partial data."""
    from datetime import datetime
    
    # Mock UnitOfWork
    uow = AsyncMock(spec=UnitOfWork)
    uow.commit = AsyncMock()
    uow.session = AsyncMock()
    
    mock_task = Task(
        id=1,
        title="Original Title",
        description="Original",
        priority=3,
        status=TaskStatus.DRAFT,
        project_id=1,
        assignee_id=None,
        created_at=datetime.utcnow()
    )
    
    updated_task = Task(
        id=1,
        title="Updated Title",
        description="Original",
        priority=3,
        status=TaskStatus.DRAFT,
        project_id=1,
        assignee_id=None,
        created_at=datetime.utcnow()
    )
    
    mock_project = Project(id=1, name="Test", description="", owner_id=1)
    
    # Mock task repository
    mock_task_repo = AsyncMock()
    mock_task_repo.get_by_id = AsyncMock(return_value=mock_task)
    mock_task_repo.update = AsyncMock(return_value=updated_task)
    uow.tasks = mock_task_repo
    
    with patch("app.services.task_service.check_project_access", new_callable=AsyncMock) as mock_check:
        mock_check.return_value = mock_project
        
        # Mock refresh
        async def mock_refresh(obj):
            pass
        uow.session.refresh = AsyncMock(side_effect=mock_refresh)
        
        task_data = TaskUpdate(title="Updated Title")
        
        result = await update_task(uow, task_id=1, task_data=task_data, user_id=1)
        
        assert result.title == "Updated Title"
        assert uow.commit.called


# Note: Test for updating to active without assignee is covered in test_pydantic_validators.py
# Pydantic validator catches this before service layer


@pytest.mark.anyio
async def test_update_task_to_active_with_assignee_succeeds():
    """Test updating task to active status with assignee succeeds."""
    from datetime import datetime

    # Mock UnitOfWork
    uow = AsyncMock(spec=UnitOfWork)
    uow.commit = AsyncMock()
    uow.session = AsyncMock()

    mock_task = Task(
        id=1,
        title="Test Task",
        priority=3,
        status=TaskStatus.DRAFT,
        project_id=1,
        assignee_id=None,
        created_at=datetime.utcnow()
    )

    updated_task = Task(
        id=1,
        title="Test Task",
        priority=3,
        status=TaskStatus.ACTIVE,
        project_id=1,
        assignee_id=1,
        created_at=datetime.utcnow()
    )

    mock_project = Project(id=1, name="Test", description="", owner_id=1)

    # Mock task repository
    mock_task_repo = AsyncMock()
    mock_task_repo.get_by_id = AsyncMock(return_value=mock_task)
    mock_task_repo.update = AsyncMock(return_value=updated_task)
    uow.tasks = mock_task_repo

    with patch("app.services.task_service.check_project_access", new_callable=AsyncMock) as mock_check:
        mock_check.return_value = mock_project

        # Mock refresh
        async def mock_refresh(obj):
            pass
        uow.session.refresh = AsyncMock(side_effect=mock_refresh)

        task_data = TaskUpdate(status=TaskStatusValue.ACTIVE, assignee_id=1)

        result = await update_task(uow, task_id=1, task_data=task_data, user_id=1)

        assert result.status == TaskStatusValue.ACTIVE
        assert uow.commit.called


@pytest.mark.anyio
async def test_create_task_no_project_access():
    """Test creating task without project access raises PermissionDenied."""
    from app.core.exceptions import PermissionDenied

    # Mock UnitOfWork
    uow = AsyncMock(spec=UnitOfWork)

    with patch("app.services.task_service.check_project_access", new_callable=AsyncMock) as mock_check:
        mock_check.side_effect = PermissionDenied("No access")

        task_data = TaskCreate(
            title="Test Task",
            status=TaskStatusValue.DRAFT
        )

        with pytest.raises(PermissionDenied):
            await create_task(uow, task_data, project_id=1, user_id=1)


@pytest.mark.anyio
async def test_list_tasks_no_project_access():
    """Test listing tasks without project access raises PermissionDenied."""
    from app.core.exceptions import PermissionDenied

    # Mock UnitOfWork
    uow = AsyncMock(spec=UnitOfWork)

    with patch("app.services.task_service.check_project_access", new_callable=AsyncMock) as mock_check:
        mock_check.side_effect = PermissionDenied("No access")

        with pytest.raises(PermissionDenied):
            await list_tasks(uow, project_id=1, user_id=1)


@pytest.mark.anyio
async def test_update_task_not_found():
    """Test updating non-existent task raises EntityNotFound."""
    # Mock UnitOfWork
    uow = AsyncMock(spec=UnitOfWork)

    # Mock get_task to raise EntityNotFound
    with patch("app.services.task_service.get_task", new_callable=AsyncMock) as mock_get:
        mock_get.side_effect = EntityNotFound(EntityName.TASK, "999")

        task_data = TaskUpdate(title="New Title")

        with pytest.raises(EntityNotFound, match=EntityName.TASK):
            await update_task(uow, task_id=999, task_data=task_data, user_id=1)


@pytest.mark.anyio
async def test_update_task_no_project_access():
    """Test updating task without project access raises PermissionDenied."""
    from app.core.exceptions import PermissionDenied
    from datetime import datetime

    # Mock UnitOfWork
    uow = AsyncMock(spec=UnitOfWork)

    mock_task = Task(
        id=1,
        title="Test Task",
        priority=3,
        status=TaskStatus.DRAFT,
        project_id=1,
        assignee_id=None,
        created_at=datetime.utcnow()
    )

    # Mock get_task
    with patch("app.services.task_service.get_task", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_task

        # Mock check_project_access to raise
        with patch("app.services.task_service.check_project_access", new_callable=AsyncMock) as mock_check:
            mock_check.side_effect = PermissionDenied("No access")

            task_data = TaskUpdate(title="New Title")

            with pytest.raises(PermissionDenied):
                await update_task(uow, task_id=1, task_data=task_data, user_id=1)


@pytest.mark.anyio
async def test_update_task_remove_assignee_from_active_fails():
    """Test updating active task to remove assignee raises ValidationError."""
    from datetime import datetime

    # Mock UnitOfWork
    uow = AsyncMock(spec=UnitOfWork)

    mock_task = Task(
        id=1,
        title="Test Task",
        priority=3,
        status=TaskStatus.ACTIVE,
        project_id=1,
        assignee_id=1,
        created_at=datetime.utcnow()
    )

    mock_project = Project(id=1, name="Test", description="", owner_id=1)

    # Mock task repository
    mock_task_repo = AsyncMock()
    mock_task_repo.get_by_id = AsyncMock(return_value=mock_task)
    uow.tasks = mock_task_repo

    with patch("app.services.task_service.check_project_access", new_callable=AsyncMock) as mock_check:
        mock_check.return_value = mock_project

        task_data = TaskUpdate(assignee_id=None)  # Remove assignee

        with pytest.raises(ValidationError, match=ErrorMessage.CANNOT_REMOVE_ASSIGNEE):
            await update_task(uow, task_id=1, task_data=task_data, user_id=1)
