# app/api/v1/tasks.py
"""Task endpoints."""
from fastapi import APIRouter, Depends, status, Query
from app.db.session import get_unit_of_work
from app.db.unit_of_work import UnitOfWork
from app.schemas.pydantic_models import TaskCreate, TaskUpdate, TaskOut, UserOut, PageOut
from app.api.v1.users import get_current_user
from app.services.task_service import create_task, get_task, list_tasks, update_task
from app.services.project_service import check_project_access
from app.core.exceptions import EntityNotFound, PermissionDenied, ValidationError
from app.core.responses import raise_http_exception, create_paginated_response
from app.core.config import get_settings
from app.core.constants import ApiRoute, RouterTag, ErrorCode, ErrorMessage

settings = get_settings()

router = APIRouter(prefix=ApiRoute.TASKS_PREFIX, tags=[RouterTag.TASKS])


@router.post("/", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
async def create_task_endpoint(
    project_id: int,
    task_data: TaskCreate,
    current_user: UserOut = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_unit_of_work)
) -> TaskOut:
    """
    Create a new task in a project.
    
    Args:
        project_id: ID of the project to create task in
        task_data: Task creation data
        current_user: Currently authenticated user (from JWT token)
        uow: Unit of Work instance
        
    Returns:
        TaskOut: Created task information
        
    Raises:
        PermissionDenied: If user doesn't have access to project (handled by exception handler)
        ValidationError: If business rules violated (handled by exception handler)
    """
    return await create_task(uow, task_data, project_id, current_user.id)


@router.get("/", response_model=PageOut)
async def list_tasks_endpoint(
    project_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1),
    current_user: UserOut = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_unit_of_work)
) -> PageOut:
    """
    List all tasks in a project with pagination.
    
    Args:
        project_id: ID of the project to list tasks from
        skip: Number of records to skip (for pagination)
        limit: Maximum number of records to return (default: 100, max: configured in settings)
        current_user: Currently authenticated user (from JWT token)
        uow: Unit of Work instance
        
    Returns:
        PageOut: Paginated list of tasks with metadata
        
    Raises:
        HTTPException: If limit exceeds maximum allowed value
        PermissionDenied: If user doesn't have access to project (handled by exception handler)
    """
    if limit > settings.PAGINATION_MAX_LIMIT:
        raise_http_exception(
            status_code=status.HTTP_400_BAD_REQUEST,
            code=ErrorCode.VALIDATION_ERROR,
            message=ErrorMessage.LIMIT_EXCEEDED.format(max=settings.PAGINATION_MAX_LIMIT)
        )
    tasks, total = await list_tasks(uow, project_id, current_user.id, skip, limit)
    return create_paginated_response(tasks, total, skip, limit)


@router.get("/{task_id}", response_model=TaskOut)
async def get_task_endpoint(
    project_id: int,
    task_id: int,
    current_user: UserOut = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_unit_of_work)
) -> TaskOut:
    """
    Get a task by ID.
    
    Args:
        project_id: ID of the project the task belongs to
        task_id: ID of the task to retrieve
        current_user: Currently authenticated user (from JWT token)
        uow: Unit of Work instance
        
    Returns:
        TaskOut: Task information
        
    Raises:
        HTTPException: If task not found in project
        EntityNotFound: If task doesn't exist (handled by exception handler)
        PermissionDenied: If user doesn't have access (handled by exception handler)
    """
    task = await get_task(uow, task_id)
    if task.project_id != project_id:
        raise_http_exception(
            status_code=status.HTTP_404_NOT_FOUND,
            code=ErrorCode.NOT_FOUND,
            message=ErrorMessage.TASK_NOT_IN_PROJECT
        )
    # Verify project access
    await check_project_access(uow, project_id, current_user.id)
    return TaskOut.model_validate(task)


@router.patch("/{task_id}", response_model=TaskOut)
async def update_task_endpoint(
    project_id: int,
    task_id: int,
    task_data: TaskUpdate,
    current_user: UserOut = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_unit_of_work)
) -> TaskOut:
    """
    Update a task.
    
    Args:
        project_id: ID of the project the task belongs to
        task_id: ID of the task to update
        task_data: Task update data (partial update)
        current_user: Currently authenticated user (from JWT token)
        uow: Unit of Work instance
        
    Returns:
        TaskOut: Updated task information
        
    Raises:
        HTTPException: If task not found in project
        EntityNotFound: If task doesn't exist (handled by exception handler)
        PermissionDenied: If user doesn't have access (handled by exception handler)
        ValidationError: If business rules violated (handled by exception handler)
    """
    task = await get_task(uow, task_id)
    if task.project_id != project_id:
        raise_http_exception(
            status_code=status.HTTP_404_NOT_FOUND,
            code=ErrorCode.NOT_FOUND,
            message=ErrorMessage.TASK_NOT_IN_PROJECT
        )
    return await update_task(uow, task_id, task_data, current_user.id)

