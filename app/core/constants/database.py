# app/core/constants/database.py
"""Database-related constants: table names, SQL queries, engine configuration."""


class Database:
    """Database SQL queries and engine configuration keys and values."""
    
    SQL_SELECT_1 = "SELECT 1"
    SQLITE_PREFIX = "sqlite"
    ENGINE_KWARG_FUTURE = "future"
    ENGINE_KWARG_ECHO = "echo"
    ENGINE_KWARG_POOL_SIZE = "pool_size"
    ENGINE_KWARG_MAX_OVERFLOW = "max_overflow"
    DEFAULT_POOL_SIZE = 10
    DEFAULT_MAX_OVERFLOW = 20


class TableName:
    """Database table names."""
    
    USERS = "users"
    TASKS = "tasks"
    PROJECTS = "projects"

