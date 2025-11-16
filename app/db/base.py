# app/db/base.py
"""SQLAlchemy Base and database initialization."""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import declarative_base

Base = declarative_base()

