# app/services/project_service.py
"""Project service for business logic operations."""
from typing import List, Tuple
from app.db.unit_of_work import UnitOfWork
from app.models.project import Project
from app.core.exceptions import EntityNotFound, PermissionDenied
from app.schemas.pydantic_models import ProjectCreate, ProjectOut
from app.core.constants.errors import ErrorMessage


async def create_project(uow: UnitOfWork, project_data: ProjectCreate, owner_id: int) -> ProjectOut:
    """
    Create a new project.
    
    Args:
        uow: Unit of Work instance
        project_data: Project creation data
        owner_id: ID of the user creating the project
        
    Returns:
        ProjectOut: Created project data
        
    Raises:
        IntegrityError: If project name conflicts with existing project
    """
    db_project = await uow.projects.create(
        name=project_data.name,
        description=project_data.description,
        owner_id=owner_id
    )
    
    await uow.commit()
    await uow.session.refresh(db_project)
    
    return ProjectOut.model_validate(db_project)


async def get_project(uow: UnitOfWork, project_id: int) -> Project:
    """
    Get a project by ID.
    
    Args:
        uow: Unit of Work instance
        project_id: ID of the project to retrieve
        
    Returns:
        Project: The project entity
        
    Raises:
        EntityNotFound: If project with given ID doesn't exist
    """
    return await uow.projects.get_by_id(project_id)


async def list_projects(
    uow: UnitOfWork, 
    owner_id: int, 
    skip: int = 0, 
    limit: int = 100
) -> Tuple[List[ProjectOut], int]:
    """
    List projects for a user with pagination.
    
    Args:
        uow: Unit of Work instance
        owner_id: ID of the user whose projects to list
        skip: Number of records to skip
        limit: Maximum number of records to return
        
    Returns:
        Tuple[List[ProjectOut], int]: List of projects and total count
    """
    projects = await uow.projects.list_by_owner(owner_id, skip, limit)
    total = await uow.projects.count_by_owner(owner_id)
    
    return [ProjectOut.model_validate(project) for project in projects], total


async def check_project_access(uow: UnitOfWork, project_id: int, user_id: int) -> Project:
    """
    Check if user has access to a project.
    
    Args:
        uow: Unit of Work instance
        project_id: ID of the project to check
        user_id: ID of the user requesting access
        
    Returns:
        Project: The project entity if access is granted
        
    Raises:
        EntityNotFound: If project doesn't exist
        PermissionDenied: If user doesn't have access to the project
    """
    # First check if project exists
    try:
        project = await uow.projects.get_by_id(project_id)
    except EntityNotFound:
        # Project doesn't exist - raise EntityNotFound (404)
        raise
    
    # Project exists, check if user owns it
    if project.owner_id != user_id:
        raise PermissionDenied(ErrorMessage.NO_PROJECT_ACCESS)
    
    return project

