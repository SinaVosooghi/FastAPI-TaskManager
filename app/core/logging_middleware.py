# app/core/logging_middleware.py
"""Request logging middleware with request ID and structured logging."""
import time
import logging
import json
import uuid
from typing import Awaitable, Callable, Optional, Union
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
from app.core.constants.http import HttpHeader
from app.core.constants.logging import LoggerName, RequestState
from app.core.constants.response import ResponseKey

logger = logging.getLogger(LoggerName.APP)


class RequestIDMiddleware(BaseHTTPMiddleware):
    """Middleware to add request ID to requests and responses."""
    
    async def dispatch(
        self, 
        request: Request, 
        call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        # Generate or get request ID
        request_id: str = request.headers.get(HttpHeader.X_REQUEST_ID) or str(uuid.uuid4())
        
        # Add request ID to request state
        setattr(request.state, RequestState.REQUEST_ID, request_id)
        
        # Process request
        response = await call_next(request)
        
        # Add request ID to response headers
        response.headers[HttpHeader.X_REQUEST_ID] = request_id
        
        return response


async def request_logger_middleware(
    request: Request, 
    call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """Log request details with structured JSON format."""
    start = time.time()
    
    # Get request ID from state (set by RequestIDMiddleware)
    request_id: Optional[str] = getattr(request.state, RequestState.REQUEST_ID, None)
    if not request_id:
        request_id = str(uuid.uuid4())
        setattr(request.state, RequestState.REQUEST_ID, request_id)
    
    # Get user ID if available (from token)
    user_id: Optional[Union[str, int]] = None
    if hasattr(request.state, RequestState.USER_ID):
        user_id = getattr(request.state, RequestState.USER_ID)
    
    response = await call_next(request)
    duration = time.time() - start
    
    # Structured logging as JSON
    log_data = {
        ResponseKey.REQUEST_ID: request_id,
        ResponseKey.USER_ID: user_id,
        ResponseKey.PATH: request.url.path,
        ResponseKey.METHOD: request.method,
        ResponseKey.STATUS_CODE: response.status_code,
        ResponseKey.DURATION_MS: round(duration * 1000, 2),
        ResponseKey.QUERY_PARAMS: dict(request.query_params) if request.query_params else None,
    }
    
    logger.info(json.dumps(log_data))
    
    return response

