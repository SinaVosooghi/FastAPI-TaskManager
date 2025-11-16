# app/core/constants/entities.py
"""Entity/model names and relationship constants."""


class EntityName:
    """Entity/model class names."""
    
    TASK = "Task"
    PROJECT = "Project"
    USER = "User"


class RelationshipClass:
    """SQLAlchemy relationship class names (as strings)."""
    
    PROJECT = "Project"
    USER = "User"
    TASK = "Task"


class CascadeOption:
    """SQLAlchemy cascade option values."""
    
    ALL_DELETE_ORPHAN = "all, delete-orphan"

