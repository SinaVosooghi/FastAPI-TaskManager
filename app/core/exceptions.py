# app/core/exceptions.py
"""Custom domain exceptions for the application."""
from typing import Optional, Dict, Any
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from app.core.responses import create_json_error_response
from app.core.constants import ErrorCode, ErrorMessage
from app.core.constants.response import ResponseKey


class EntityNotFound(Exception):
    """Raised when an entity is not found in the database."""
    
    def __init__(self, entity: str, identifier: str):
        self.entity = entity
        self.identifier = identifier
        super().__init__(ErrorMessage.ENTITY_NOT_FOUND_WITH_ID.format(entity=entity, identifier=identifier))


class PermissionDenied(Exception):
    """Raised when a user doesn't have permission to perform an action."""
    
    def __init__(self, message: str = ErrorMessage.PERMISSION_DENIED):
        self.message = message
        super().__init__(message)


class ValidationError(Exception):
    """Raised when business logic validation fails."""
    
    def __init__(self, message: str, fields: Optional[Dict[str, Any]] = None):
        self.message = message
        self.fields = fields or {}
        super().__init__(message)


class IntegrityError(Exception):
    """Raised when a database integrity constraint is violated."""
    
    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


def setup_exception_handlers(app: FastAPI) -> None:
    """Register exception handlers for the FastAPI application."""
    
    @app.exception_handler(EntityNotFound)
    async def handle_not_found(request: Request, exc: EntityNotFound) -> JSONResponse:
        return create_json_error_response(
            status_code=404,
            code=ErrorCode.NOT_FOUND,
            message=ErrorMessage.ENTITY_NOT_FOUND.format(entity=exc.entity)
        )
    
    @app.exception_handler(PermissionDenied)
    async def handle_permission_denied(request: Request, exc: PermissionDenied) -> JSONResponse:
        return create_json_error_response(
            status_code=403,
            code=ErrorCode.PERMISSION_DENIED,
            message=str(exc)
        )
    
    @app.exception_handler(ValidationError)
    async def handle_validation_error(request: Request, exc: ValidationError) -> JSONResponse:
        return create_json_error_response(
            status_code=422,
            code=ErrorCode.VALIDATION_ERROR,
            message=str(exc),
            fields=exc.fields
        )
    
    @app.exception_handler(IntegrityError)
    async def handle_integrity_error(request: Request, exc: IntegrityError) -> JSONResponse:
        return create_json_error_response(
            status_code=400,
            code=ErrorCode.INTEGRITY_ERROR,
            message=str(exc)
        )
    
    @app.exception_handler(HTTPException)
    async def handle_http_exception(request: Request, exc: HTTPException) -> JSONResponse:
        """Standardize HTTPException responses to consistent format."""
        # If detail is already a dict with code/message, use it
        if isinstance(exc.detail, dict) and ResponseKey.CODE in exc.detail:
            return JSONResponse(
                status_code=exc.status_code,
                content={ResponseKey.DETAIL: exc.detail},
                headers=exc.headers
            )
        
        # Convert string or other formats to standardized format
        if isinstance(exc.detail, str):
            # Map common status codes to error codes
            code_map: dict[int, str] = {
                401: ErrorCode.NOT_AUTHENTICATED,
                403: ErrorCode.PERMISSION_DENIED,
                404: ErrorCode.NOT_FOUND,
                422: ErrorCode.VALIDATION_ERROR,
            }
            code = code_map.get(exc.status_code, ErrorCode.HTTP_ERROR)
            return create_json_error_response(
                status_code=exc.status_code,
                code=code,
                message=exc.detail
            )
        
        # Fallback for other types
        response = create_json_error_response(
            status_code=exc.status_code,
            code=ErrorCode.HTTP_ERROR,
            message=str(exc.detail)
        )
        # Preserve original headers
        if exc.headers:
            for key, value in exc.headers.items():
                response.headers[key] = value
        return response

