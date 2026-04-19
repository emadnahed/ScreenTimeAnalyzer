"""Base model classes for the ScreenTime Analyzer application."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class GoalType(Enum):
    """Type of goal - limiting a specific app or category."""

    APP = "app"
    CATEGORY = "category"
    TOTAL = "total"


class GoalPeriod(Enum):
    """Period for goal tracking."""

    DAILY = "daily"
    WEEKLY = "weekly"


class ImportSource(Enum):
    """Source of imported data."""

    CSV = "csv"
    IOS_SCREENTIME = "ios_screentime"
    ANDROID_WELLBEING = "android_wellbeing"


class ImportStatus(Enum):
    """Status of an import operation."""

    SUCCESS = "success"
    PARTIAL = "partial"
    FAILED = "failed"


@dataclass
class Category:
    """Represents an app category for grouping and analysis."""

    id: Optional[int] = None
    name: str = ""
    color: str = "#6366f1"
    icon: str = "folder"
    is_default: bool = False
    sort_order: int = 0
    created_at: datetime = field(default_factory=datetime.now)

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("Category name cannot be empty")


@dataclass
class AppUsage:
    """Represents a single app usage record."""

    id: Optional[int] = None
    app_name: str = ""
    category_id: Optional[int] = None
    usage_date: datetime = field(default_factory=datetime.now)
    usage_minutes: int = 0
    notifications: int = 0
    times_opened: int = 0
    source: ImportSource = ImportSource.CSV
    created_at: datetime = field(default_factory=datetime.now)

    # Optional joined field
    category_name: Optional[str] = None

    def __post_init__(self) -> None:
        if not self.app_name:
            raise ValueError("App name cannot be empty")
        if self.usage_minutes < 0:
            raise ValueError("Usage minutes cannot be negative")
        if self.notifications < 0:
            raise ValueError("Notifications cannot be negative")
        if self.times_opened < 0:
            raise ValueError("Times opened cannot be negative")

    @property
    def usage_hours(self) -> float:
        """Return usage in hours."""
        return self.usage_minutes / 60.0


@dataclass
class AppCategoryMapping:
    """Maps an app name to a category."""

    id: Optional[int] = None
    app_name: str = ""
    category_id: int = 0

    def __post_init__(self) -> None:
        if not self.app_name:
            raise ValueError("App name cannot be empty")


@dataclass
class Goal:
    """Represents a usage goal/limit."""

    id: Optional[int] = None
    name: str = ""
    goal_type: GoalType = GoalType.APP
    period: GoalPeriod = GoalPeriod.DAILY
    target_minutes: int = 60
    app_name: Optional[str] = None
    category_id: Optional[int] = None
    start_time: Optional[str] = None  # HH:MM format for time-based goals
    end_time: Optional[str] = None
    is_active: bool = True
    created_at: datetime = field(default_factory=datetime.now)

    # Optional joined/computed fields
    category_name: Optional[str] = None
    current_progress: int = 0

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("Goal name cannot be empty")
        if self.target_minutes <= 0:
            raise ValueError("Target minutes must be positive")
        if self.goal_type == GoalType.APP and not self.app_name:
            raise ValueError("App name is required for app-type goals")
        if self.goal_type == GoalType.CATEGORY and not self.category_id:
            raise ValueError("Category ID is required for category-type goals")

    @property
    def progress_percentage(self) -> float:
        """Return progress as a percentage (can exceed 100%)."""
        return (self.current_progress / self.target_minutes) * 100

    @property
    def is_exceeded(self) -> bool:
        """Return whether the goal has been exceeded."""
        return self.current_progress > self.target_minutes

    @property
    def is_warning(self) -> bool:
        """Return whether usage is at 80% or more of the goal."""
        return self.progress_percentage >= 80


@dataclass
class GoalProgressLog:
    """Logs goal progress for historical tracking."""

    id: Optional[int] = None
    goal_id: int = 0
    log_date: datetime = field(default_factory=datetime.now)
    target_minutes: int = 0
    actual_minutes: int = 0
    was_exceeded: bool = False

    @property
    def adherence_percentage(self) -> float:
        """Return how well the goal was adhered to (100% = exactly at target)."""
        if self.target_minutes == 0:
            return 0.0
        return min(100.0, (self.target_minutes / max(self.actual_minutes, 1)) * 100)


@dataclass
class Setting:
    """Represents an application setting."""

    key: str = ""
    value: str = ""
    updated_at: datetime = field(default_factory=datetime.now)

    def __post_init__(self) -> None:
        if not self.key:
            raise ValueError("Setting key cannot be empty")


@dataclass
class ImportHistory:
    """Records history of data imports."""

    id: Optional[int] = None
    source_type: ImportSource = ImportSource.CSV
    file_path: str = ""
    records_imported: int = 0
    records_skipped: int = 0
    import_date: datetime = field(default_factory=datetime.now)
    status: ImportStatus = ImportStatus.SUCCESS
    error_message: Optional[str] = None

    @property
    def total_records(self) -> int:
        """Return total records processed."""
        return self.records_imported + self.records_skipped

    @property
    def success_rate(self) -> float:
        """Return percentage of successfully imported records."""
        if self.total_records == 0:
            return 0.0
        return (self.records_imported / self.total_records) * 100


@dataclass
class DailyStats:
    """Aggregated daily statistics."""

    date: datetime = field(default_factory=datetime.now)
    total_usage_minutes: int = 0
    total_notifications: int = 0
    total_times_opened: int = 0
    app_count: int = 0
    top_app: Optional[str] = None
    top_app_usage: int = 0

    @property
    def average_per_app(self) -> float:
        """Return average usage per app."""
        if self.app_count == 0:
            return 0.0
        return self.total_usage_minutes / self.app_count


@dataclass
class WeeklyTrend:
    """Weekly trend data for comparison."""

    week_start: datetime = field(default_factory=datetime.now)
    week_end: datetime = field(default_factory=datetime.now)
    total_usage_minutes: int = 0
    avg_daily_usage: float = 0.0
    change_from_previous: Optional[float] = None  # Percentage change
    top_apps: list[tuple[str, int]] = field(default_factory=list)
