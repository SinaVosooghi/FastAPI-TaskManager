# app/core/responses.py
"""Reusable response utilities for standardized error handling and pagination."""
from typing import Any, List, Optional, Dict
from fastapi import HTTPException
from fastapi.responses import JSONResponse
from app.schemas.pydantic_models import PageOut, PageMeta
from app.core.constants.response import ResponseKey
from app.core.constants.http import HttpHeader


def create_error_detail(code: str, message: str, fields: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Create a standardized error detail structure.
    
    Args:
        code: Error code (e.g., "not_found", "validation_error")
        message: Human-readable error message
        fields: Optional dictionary of field-specific errors
        
    Returns:
        dict: Standardized error detail structure
    """
    return {
        ResponseKey.CODE: code,
        ResponseKey.MESSAGE: message,
        ResponseKey.FIELDS: fields or {}
    }


def create_json_error_response(
    status_code: int,
    code: str,
    message: str,
    fields: Optional[Dict[str, Any]] = None
) -> JSONResponse:
    """
    Create a standardized JSONResponse for exception handlers.
    
    Args:
        status_code: HTTP status code
        code: Error code (e.g., "not_found", "validation_error")
        message: Human-readable error message
        fields: Optional dictionary of field-specific errors
        
    Returns:
        JSONResponse: Standardized error response
    """
    return JSONResponse(
        status_code=status_code,
        content={ResponseKey.DETAIL: create_error_detail(code, message, fields)}
    )


def raise_http_exception(
    status_code: int,
    code: str,
    message: str,
    fields: Optional[Dict[str, Any]] = None,
    headers: Optional[Dict[str, str]] = None
) -> None:
    """
    Raise an HTTPException with standardized format.
    
    Args:
        status_code: HTTP status code
        code: Error code (e.g., "not_found", "validation_error")
        message: Human-readable error message
        fields: Optional dictionary of field-specific errors
        headers: Optional HTTP headers (automatically adds WWW-Authenticate for 401)
        
    Raises:
        HTTPException: With standardized error detail format
    """
    # Automatically add WWW-Authenticate header for 401 errors
    if status_code == 401 and headers is None:
        headers = {HttpHeader.WWW_AUTHENTICATE: HttpHeader.BEARER}
    elif headers is None:
        headers = {}
    
    raise HTTPException(
        status_code=status_code,
        detail=create_error_detail(code, message, fields),
        headers=headers
    )


def create_paginated_response(
    items: List[Any],
    total: int,
    skip: int,
    limit: int
) -> PageOut:
    """
    Create a paginated response with standardized format.
    
    Args:
        items: List of items to paginate (can be Pydantic models or dicts)
        total: Total number of items available
        skip: Number of items skipped
        limit: Maximum number of items per page
        
    Returns:
        PageOut: Paginated response with metadata
    """
    page = (skip // limit) + 1 if limit > 0 else 1
    
    # Convert Pydantic models to dicts if needed
    serialized_items = [
        item.model_dump() if hasattr(item, "model_dump") else item
        for item in items
    ]
    
    return PageOut(
        items=serialized_items,
        meta=PageMeta(total=total, page=page, size=len(items))
    )

