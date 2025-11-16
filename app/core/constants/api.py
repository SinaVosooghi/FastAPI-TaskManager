# app/core/constants/api.py
"""API routes, prefixes, and router tags constants."""


class ApiRoute:
    """API route paths and prefixes."""
    
    PREFIX = "/api/v1"
    AUTH_PREFIX = "/auth"
    PROJECTS_PREFIX = "/projects"
    TASKS_PREFIX = "/projects/{project_id}/tasks"
    TOKEN_URL = "/api/v1/auth/token"
    HEALTH = "/health"
    DOCS = "/docs"
    ROOT = "/"


class RouterTag:
    """FastAPI router tags for API documentation."""
    
    AUTH = "auth"
    PROJECTS = "projects"
    TASKS = "tasks"

