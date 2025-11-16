# tests/unit/test_pydantic_validators.py
"""Unit tests for Pydantic validators."""
import pytest
from datetime import date, timedelta
from pydantic import ValidationError
from app.schemas.pydantic_models import (
    UserCreate,
    TaskCreate,
    TaskUpdate
)
from app.core.constants.status import TaskStatusValue


def test_usercreate_username_normalization():
    """Test username normalization (lowercase and strip)."""
    user = UserCreate(
        username="  TESTUSER  ",
        email="test@example.com",
        password="TestPass123!"
    )
    
    assert user.username == "testuser"  # Lowercase and stripped


def test_usercreate_username_min_length():
    """Test username minimum length validation."""
    with pytest.raises(ValidationError):
        UserCreate(
            username="ab",  # Too short (min 3)
            email="test@example.com",
            password="TestPass123!"
        )


def test_usercreate_username_max_length():
    """Test username maximum length validation."""
    with pytest.raises(ValidationError):
        UserCreate(
            username="a" * 31,  # Too long (max 30)
            email="test@example.com",
            password="TestPass123!"
        )


def test_usercreate_email_validation():
    """Test email format validation."""
    with pytest.raises(ValidationError):
        UserCreate(
            username="testuser",
            email="invalid-email",  # Invalid format
            password="TestPass123!"
        )


def test_usercreate_password_min_length():
    """Test password minimum length validation."""
    with pytest.raises(ValidationError):
        UserCreate(
            username="testuser",
            email="test@example.com",
            password="Short1!"  # Too short (min 8)
        )


def test_usercreate_extra_fields_forbidden():
    """Test that extra fields are rejected (extra='forbid')."""
    with pytest.raises(ValidationError):
        UserCreate(
            username="testuser",
            email="test@example.com",
            password="TestPass123!",
            extra_field="should be rejected"  # Extra field
        )


def test_taskcreate_active_without_assignee_fails():
    """Test that active task without assignee raises ValidationError."""
    with pytest.raises(ValidationError, match="assignee"):
        TaskCreate(
            title="Test Task",
            status=TaskStatusValue.ACTIVE,
            priority=3,
            assignee_id=None  # Missing assignee
        )


def test_taskcreate_active_with_assignee_succeeds():
    """Test that active task with assignee succeeds."""
    task = TaskCreate(
        title="Test Task",
        status=TaskStatusValue.ACTIVE,
        priority=3,
        assignee_id=1  # Has assignee
    )
    
    assert task.status == TaskStatusValue.ACTIVE
    assert task.assignee_id == 1


def test_taskcreate_past_due_date_fails():
    """Test that task with past due_date raises ValidationError."""
    with pytest.raises(ValidationError, match="past"):
        TaskCreate(
            title="Test Task",
            status=TaskStatusValue.DRAFT,
            due_date=date.today() - timedelta(days=1)  # Past date
        )


def test_taskcreate_future_due_date_succeeds():
    """Test that task with future due_date succeeds."""
    task = TaskCreate(
        title="Test Task",
        status=TaskStatusValue.DRAFT,
        due_date=date.today() + timedelta(days=7)  # Future date
    )
    
    assert task.due_date == date.today() + timedelta(days=7)


def test_taskcreate_title_stripping():
    """Test that title is stripped of whitespace."""
    task = TaskCreate(
        title="  Test Task  ",
        status=TaskStatusValue.DRAFT
    )
    
    assert task.title == "Test Task"  # Stripped


def test_taskcreate_priority_range():
    """Test priority range validation (1-5)."""
    # Valid priority
    task = TaskCreate(title="Test", priority=3)
    assert task.priority == 3
    
    # Too low
    with pytest.raises(ValidationError):
        TaskCreate(title="Test", priority=0)
    
    # Too high
    with pytest.raises(ValidationError):
        TaskCreate(title="Test", priority=6)


def test_taskupdate_active_without_assignee_fails():
    """Test that updating to active status without assignee raises ValidationError."""
    with pytest.raises(ValidationError, match="assignee"):
        TaskUpdate(
            status=TaskStatusValue.ACTIVE,
            assignee_id=None  # Missing assignee
        )


def test_taskupdate_active_with_assignee_succeeds():
    """Test that updating to active status with assignee succeeds."""
    task = TaskUpdate(
        status=TaskStatusValue.ACTIVE,
        assignee_id=1  # Has assignee
    )
    
    assert task.status == TaskStatusValue.ACTIVE
    assert task.assignee_id == 1


def test_taskupdate_partial_update():
    """Test that TaskUpdate allows partial updates (all fields optional)."""
    # Only update title
    task = TaskUpdate(title="New Title")
    assert task.title == "New Title"
    assert task.status is None
    assert task.priority is None
    
    # Only update status (with assignee)
    task = TaskUpdate(status=TaskStatusValue.ACTIVE, assignee_id=1)
    assert task.status == TaskStatusValue.ACTIVE
    assert task.title is None


def test_taskupdate_extra_fields_forbidden():
    """Test that TaskUpdate rejects extra fields."""
    with pytest.raises(ValidationError):
        TaskUpdate(
            title="Test Task",
            extra_field="should be rejected"
        )

