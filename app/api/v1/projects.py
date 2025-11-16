# app/api/v1/projects.py
"""Project endpoints."""
from fastapi import APIRouter, Depends, status, Query
from app.db.session import get_unit_of_work
from app.db.unit_of_work import UnitOfWork
from app.schemas.pydantic_models import ProjectCreate, ProjectOut, UserOut, PageOut
from app.api.v1.users import get_current_user
from app.services.project_service import create_project, get_project, list_projects, check_project_access
from app.core.exceptions import EntityNotFound, PermissionDenied
from app.core.responses import create_paginated_response, raise_http_exception
from app.core.config import get_settings
from app.core.constants import ApiRoute, RouterTag, ErrorCode, ErrorMessage

settings = get_settings()

router = APIRouter(prefix=ApiRoute.PROJECTS_PREFIX, tags=[RouterTag.PROJECTS])


@router.post("/", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
async def create_project_endpoint(
    project_data: ProjectCreate,
    current_user: UserOut = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_unit_of_work)
) -> ProjectOut:
    """
    Create a new project.
    
    Args:
        project_data: Project creation data
        current_user: Currently authenticated user (from JWT token)
        uow: Unit of Work instance
        
    Returns:
        ProjectOut: Created project information
    """
    return await create_project(uow, project_data, current_user.id)


@router.get("/{project_id}", response_model=ProjectOut)
async def get_project_endpoint(
    project_id: int,
    current_user: UserOut = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_unit_of_work)
) -> ProjectOut:
    """
    Get a project by ID.
    
    Args:
        project_id: ID of the project to retrieve
        current_user: Currently authenticated user (from JWT token)
        uow: Unit of Work instance
        
    Returns:
        ProjectOut: Project information
        
    Raises:
        EntityNotFound: If project doesn't exist (handled by exception handler)
        PermissionDenied: If user doesn't have access (handled by exception handler)
    """
    project = await check_project_access(uow, project_id, current_user.id)
    return ProjectOut.model_validate(project)


@router.get("/", response_model=PageOut)
async def list_projects_endpoint(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1),
    current_user: UserOut = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_unit_of_work)
) -> PageOut:
    """
    List all projects for the current user with pagination.
    
    Args:
        skip: Number of records to skip (for pagination)
        limit: Maximum number of records to return (default: 100, max: configured in settings)
        current_user: Currently authenticated user (from JWT token)
        uow: Unit of Work instance
        
    Returns:
        PageOut: Paginated list of user's projects with metadata
        
    Raises:
        HTTPException: If limit exceeds maximum allowed value
    """
    if limit > settings.PAGINATION_MAX_LIMIT:
        raise_http_exception(
            status_code=status.HTTP_400_BAD_REQUEST,
            code=ErrorCode.VALIDATION_ERROR,
            message=ErrorMessage.LIMIT_EXCEEDED.format(max=settings.PAGINATION_MAX_LIMIT)
        )
    projects, total = await list_projects(uow, current_user.id, skip, limit)
    return create_paginated_response(projects, total, skip, limit)

