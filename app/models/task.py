# app/models/task.py
"""Task ORM model."""
from datetime import datetime, date
from sqlalchemy import Column, Integer, String, Date, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship
import enum
from app.db.base import Base
from app.core.constants.database import TableName
from app.core.constants.entities import RelationshipClass
from app.core.constants.status import TaskStatusValue


class TaskStatus(str, enum.Enum):
    DRAFT = TaskStatusValue.DRAFT
    ACTIVE = TaskStatusValue.ACTIVE
    DONE = TaskStatusValue.DONE


class Task(Base):
    __tablename__ = TableName.TASKS
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False, index=True)
    description = Column(String(1000), nullable=True)
    priority = Column(Integer, default=3, nullable=False)
    status: TaskStatus = Column(Enum(TaskStatus), default=TaskStatus.DRAFT, nullable=False, index=True)  # type: ignore[assignment]
    due_date = Column(Date, nullable=True, index=True)
    assignee_id = Column(Integer, ForeignKey(f"{TableName.USERS}.id"), nullable=True, index=True)
    project_id = Column(Integer, ForeignKey(f"{TableName.PROJECTS}.id"), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    project = relationship(RelationshipClass.PROJECT, back_populates="tasks", foreign_keys=[project_id])
    assignee = relationship(RelationshipClass.USER, back_populates="assigned_tasks", foreign_keys=[assignee_id])

