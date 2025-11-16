# app/services/task_service.py
"""Task service for business logic operations."""
from typing import List, Tuple
from app.db.unit_of_work import UnitOfWork
from app.models.task import Task, TaskStatus
from app.core.exceptions import EntityNotFound, ValidationError
from app.schemas.pydantic_models import TaskCreate, TaskUpdate, TaskOut
from app.services.project_service import check_project_access
from app.core.constants.errors import ErrorMessage


async def create_task(
    uow: UnitOfWork,
    task_data: TaskCreate,
    project_id: int,
    user_id: int
) -> TaskOut:
    """
    Create a new task in a project.
    
    Args:
        uow: Unit of Work instance
        task_data: Task creation data
        project_id: ID of the project to create task in
        user_id: ID of the user creating the task
        
    Returns:
        TaskOut: Created task data
        
    Raises:
        PermissionDenied: If user doesn't have access to the project
        ValidationError: If business rules are violated (e.g., active task without assignee)
    """
    # Verify project access
    await check_project_access(uow, project_id, user_id)
    
    db_task = await uow.tasks.create(
        title=task_data.title,
        description=task_data.description,
        priority=task_data.priority,
        status=TaskStatus(task_data.status),
        due_date=task_data.due_date,
        assignee_id=task_data.assignee_id,
        project_id=project_id
    )
    
    await uow.commit()
    await uow.session.refresh(db_task)
    
    return TaskOut.model_validate(db_task)


async def get_task(uow: UnitOfWork, task_id: int) -> Task:
    """
    Get a task by ID.
    
    Args:
        uow: Unit of Work instance
        task_id: ID of the task to retrieve
        
    Returns:
        Task: The task entity
        
    Raises:
        EntityNotFound: If task with given ID doesn't exist
    """
    return await uow.tasks.get_by_id(task_id)


async def list_tasks(
    uow: UnitOfWork,
    project_id: int,
    user_id: int,
    skip: int = 0,
    limit: int = 100
) -> Tuple[List[TaskOut], int]:
    """
    List tasks for a project with pagination.
    
    Args:
        uow: Unit of Work instance
        project_id: ID of the project to list tasks from
        user_id: ID of the user requesting the list
        skip: Number of records to skip
        limit: Maximum number of records to return
        
    Returns:
        Tuple[List[TaskOut], int]: List of tasks and total count
        
    Raises:
        PermissionDenied: If user doesn't have access to the project
    """
    # Verify project access
    await check_project_access(uow, project_id, user_id)
    
    tasks = await uow.tasks.list_by_project(project_id, skip, limit)
    total = await uow.tasks.count_by_project(project_id)
    
    return [TaskOut.model_validate(task) for task in tasks], total


async def update_task(
    uow: UnitOfWork,
    task_id: int,
    task_data: TaskUpdate,
    user_id: int
) -> TaskOut:
    """
    Update a task.
    
    Args:
        uow: Unit of Work instance
        task_id: ID of the task to update
        task_data: Task update data (partial)
        user_id: ID of the user updating the task
        
    Returns:
        TaskOut: Updated task data
        
    Raises:
        EntityNotFound: If task doesn't exist
        PermissionDenied: If user doesn't have access to the task's project
        ValidationError: If business rules are violated (e.g., active task without assignee)
    """
    task = await get_task(uow, task_id)
    
    # Verify project access
    await check_project_access(uow, int(task.project_id), user_id)
    
    # Determine final status and assignee after update
    final_status = TaskStatus(task_data.status) if task_data.status is not None else task.status
    final_assignee_id = task_data.assignee_id if task_data.assignee_id is not None else task.assignee_id
    
    # Business rule: cannot remove assignee from active task or set active without assignee
    if final_status == TaskStatus.ACTIVE and final_assignee_id is None:
        raise ValidationError(ErrorMessage.ACTIVE_TASK_REQUIRES_ASSIGNEE)
    
    # Business rule: cannot explicitly set assignee_id to None if task is or becomes active
    if task_data.assignee_id is None and (task.status == TaskStatus.ACTIVE or final_status == TaskStatus.ACTIVE):
        raise ValidationError(ErrorMessage.CANNOT_REMOVE_ASSIGNEE)
    
    # Prepare update kwargs
    update_kwargs: dict[str, object] = {}
    if task_data.title is not None:
        update_kwargs["title"] = task_data.title
    if task_data.description is not None:
        update_kwargs["description"] = task_data.description
    if task_data.priority is not None:
        update_kwargs["priority"] = task_data.priority
    if task_data.status is not None:
        update_kwargs["status"] = TaskStatus(task_data.status)
    if task_data.due_date is not None:
        update_kwargs["due_date"] = task_data.due_date
    if task_data.assignee_id is not None:
        update_kwargs["assignee_id"] = task_data.assignee_id
    
    # Update task
    task = await uow.tasks.update(task, **update_kwargs)
    
    # Final check: if task is active after update, ensure it has assignee
    if task.status == TaskStatus.ACTIVE and task.assignee_id is None:
        raise ValidationError(ErrorMessage.ACTIVE_TASK_REQUIRES_ASSIGNEE)
    
    await uow.commit()
    await uow.session.refresh(task)
    
    return TaskOut.model_validate(task)

