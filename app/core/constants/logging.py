# app/core/constants/logging.py
"""Logging-related constants: logger names, request state, middleware."""


class LoggerName:
    """Logger names."""
    
    APP = "app"


class RequestState:
    """Request state attribute names."""
    
    REQUEST_ID = "request_id"
    USER_ID = "user_id"


class Middleware:
    """Middleware type constants."""
    
    HTTP = "http"

