# app/models/user.py
"""User ORM model."""
from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.orm import relationship
from app.db.base import Base
from app.core.constants.database import TableName
from app.core.constants.entities import RelationshipClass


class User(Base):
    __tablename__ = TableName.USERS
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(30), unique=True, index=True, nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    owned_projects = relationship(RelationshipClass.PROJECT, back_populates="owner", foreign_keys="Project.owner_id")
    assigned_tasks = relationship(RelationshipClass.TASK, back_populates="assignee", foreign_keys="Task.assignee_id")

