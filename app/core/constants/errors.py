# app/core/constants/errors.py
"""Error codes and error messages constants."""


class ErrorCode:
    """HTTP error codes for standardized error responses."""
    
    NOT_FOUND = "not_found"
    PERMISSION_DENIED = "permission_denied"
    VALIDATION_ERROR = "validation_error"
    INTEGRITY_ERROR = "integrity_error"
    NOT_AUTHENTICATED = "not_authenticated"
    HTTP_ERROR = "http_error"
    INVALID_CREDENTIALS = "invalid_credentials"
    INVALID_TOKEN = "invalid_token"


class ErrorMessage:
    """Error message templates and static error messages."""
    
    PERMISSION_DENIED = "Permission denied"
    ENTITY_NOT_FOUND = "{entity} not found"
    ENTITY_NOT_FOUND_WITH_ID = "{entity} with identifier '{identifier}' not found"
    USERNAME_EXISTS = "Username '{username}' already exists"
    EMAIL_EXISTS = "Email '{email}' already exists"
    INCORRECT_CREDENTIALS = "Incorrect username or password"
    INVALID_CREDENTIALS = "Could not validate credentials"
    TASK_NOT_IN_PROJECT = "Task not found in this project"
    LIMIT_EXCEEDED = "limit cannot exceed {max}"
    ACTIVE_TASK_REQUIRES_ASSIGNEE = "active tasks require assignee_id"
    CANNOT_REMOVE_ASSIGNEE = "cannot remove assignee from active task"
    NO_PROJECT_ACCESS = "You don't have access to this project"
    DUE_DATE_PAST_ERROR = "due_date cannot be in the past"

