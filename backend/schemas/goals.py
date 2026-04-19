"""Goal-related schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class GoalBase(BaseModel):
    """Base goal schema."""

    name: str = Field(..., min_length=1, max_length=100)
    target_minutes: int = Field(..., gt=0)
    goal_type: str = Field(default="app", pattern="^(app|category|total)$")
    period: str = Field(default="daily", pattern="^(daily|weekly)$")
    app_name: Optional[str] = None
    category_id: Optional[int] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None


class GoalCreate(GoalBase):
    """Schema for creating a goal."""

    pass


class GoalUpdate(BaseModel):
    """Schema for updating a goal."""

    name: Optional[str] = Field(None, min_length=1, max_length=100)
    target_minutes: Optional[int] = Field(None, gt=0)
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    is_active: Optional[bool] = None


class GoalResponse(BaseModel):
    """Goal response schema."""

    id: int
    name: str
    goal_type: str
    period: str
    target_minutes: int
    app_name: Optional[str] = None
    category_id: Optional[int] = None
    category_name: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    is_active: bool
    created_at: str


class GoalProgressResponse(GoalResponse):
    """Goal with progress response schema."""

    current_progress: int = 0
    progress_percentage: float = 0.0
    is_exceeded: bool = False
    is_warning: bool = False


class GoalHistoryItem(BaseModel):
    """Goal history item."""

    log_date: str
    target_minutes: int
    actual_minutes: int
    was_exceeded: bool
    adherence_percentage: float
