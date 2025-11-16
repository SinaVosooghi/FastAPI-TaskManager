# app/schemas/pydantic_models.py
"""Pydantic models for request/response validation."""
from __future__ import annotations
from typing import Annotated, List, Optional, Literal, Any
from typing_extensions import Self
from datetime import datetime, date
from pydantic import BaseModel, ConfigDict, Field, EmailStr, StrictInt, StrictStr
from pydantic import field_validator, model_validator
from app.core.constants.status import TaskStatusValue
from app.core.constants.security import TokenType
from app.core.constants.errors import ErrorMessage

# ---------------------------
# Authentication DTOs
# ---------------------------
class UserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: Annotated[StrictStr, Field(min_length=3, max_length=30)]
    email: EmailStr
    password: Annotated[StrictStr, Field(min_length=8)]

    @field_validator("username", mode="before")
    @classmethod
    def normalize_username(cls, v: Any) -> str:
        if isinstance(v, str):
            return v.strip().lower()
        return str(v).strip().lower()

class UserLogin(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: StrictStr
    password: StrictStr

class Token(BaseModel):
    model_config = ConfigDict(extra="forbid")
    access_token: str
    token_type: Literal["bearer"] = TokenType.BEARER  # type: ignore[assignment,valid-type]
    expires_in: Optional[int] = None

# ---------------------------
# Output Models (from ORM)
# ---------------------------
class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    email: EmailStr
    created_at: datetime

# ---------------------------
# Projects
# ---------------------------
class ProjectCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Annotated[StrictStr, Field(min_length=3, max_length=120)]
    description: Optional[str] = None

class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    description: Optional[str]
    owner_id: int
    created_at: datetime

# ---------------------------
# Tasks
# ---------------------------
class TaskCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Annotated[StrictStr, Field(min_length=3, max_length=200)]
    description: Optional[str] = None
    priority: Annotated[StrictInt, Field(ge=1, le=5)] = 3
    status: Literal["draft", "active", "done"] = TaskStatusValue.DRAFT  # type: ignore[assignment,valid-type]
    due_date: Optional[date] = None
    assignee_id: Optional[int] = None

    @field_validator("title", mode="before")
    @classmethod
    def strip_title(cls, v: Any) -> str:
        if isinstance(v, str):
            return v.strip()
        return str(v).strip()

    @model_validator(mode="after")
    def validate_business_rules(self) -> Self:
        # Example: active tasks must have an assignee.
        if self.status == TaskStatusValue.ACTIVE and not self.assignee_id:
            raise ValueError(ErrorMessage.ACTIVE_TASK_REQUIRES_ASSIGNEE)
        if self.due_date and self.due_date < date.today():
            raise ValueError(ErrorMessage.DUE_DATE_PAST_ERROR)
        return self

class TaskUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Optional[Annotated[StrictStr, Field(min_length=3, max_length=200)]] = None
    description: Optional[str] = None
    priority: Optional[Annotated[StrictInt, Field(ge=1, le=5)]] = None
    status: Optional[Literal["draft", "active", "done"]] = None  # type: ignore[valid-type]
    due_date: Optional[date] = None
    assignee_id: Optional[int] = None

    @model_validator(mode="after")
    def cross_field_check(self) -> Self:
        # If status is being set to active and assignee is missing -> invalid
        # Only check if status is explicitly set to "active"
        if self.status == TaskStatusValue.ACTIVE and self.assignee_id is None:
            raise ValueError(ErrorMessage.ACTIVE_TASK_REQUIRES_ASSIGNEE)
        # Reject past due dates
        if self.due_date and self.due_date < date.today():
            raise ValueError(ErrorMessage.DUE_DATE_PAST_ERROR)
        return self

class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    description: Optional[str]
    priority: int
    status: str
    due_date: Optional[date]
    assignee_id: Optional[int]
    project_id: int
    created_at: datetime

# ---------------------------
# Pagination / Generic types
# ---------------------------
class PageMeta(BaseModel):
    """Pagination metadata."""
    total: int
    page: int
    size: int

class PageOut(BaseModel):
    """Paginated response wrapper."""
    model_config = ConfigDict(extra="forbid")
    items: List[dict]
    meta: PageMeta

