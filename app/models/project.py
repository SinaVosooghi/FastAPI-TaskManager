# app/models/project.py
"""Project ORM model."""
from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.db.base import Base
from app.core.constants.database import TableName
from app.core.constants.entities import RelationshipClass, CascadeOption


class Project(Base):
    __tablename__ = TableName.PROJECTS
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False, index=True)
    description = Column(String(1000), nullable=True)
    owner_id = Column(Integer, ForeignKey(f"{TableName.USERS}.id"), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    owner = relationship(RelationshipClass.USER, back_populates="owned_projects", foreign_keys=[owner_id])
    tasks = relationship(RelationshipClass.TASK, back_populates="project", cascade=CascadeOption.ALL_DELETE_ORPHAN)

