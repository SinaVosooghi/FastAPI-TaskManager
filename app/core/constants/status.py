# app/core/constants/status.py
"""Status values for health checks and task status."""


class HealthStatus:
    """Health check status values."""
    
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    DEGRADED = "degraded"


class TaskStatusValue:
    """Task status string values."""
    
    DRAFT = "draft"
    ACTIVE = "active"
    DONE = "done"

