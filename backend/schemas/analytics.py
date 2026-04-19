"""Analytics-related schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class UsageSummaryResponse(BaseModel):
    """Usage summary statistics."""

    total_minutes: int = 0
    total_hours: float = 0.0
    avg_daily_minutes: float = 0.0
    total_notifications: int = 0
    total_opens: int = 0
    unique_apps: int = 0
    unique_days: int = 0
    most_used_app: Optional[str] = None
    most_used_app_minutes: int = 0
    least_used_app: Optional[str] = None
    least_used_app_minutes: int = 0
    notifications_per_minute: float = 0.0


class DailyStatsResponse(BaseModel):
    """Daily statistics response."""

    date: str
    total_usage_minutes: int
    total_notifications: int
    total_times_opened: int
    app_count: int
    top_app: Optional[str] = None
    top_app_usage: int = 0


class CategoryBreakdownItem(BaseModel):
    """Category breakdown item for pie charts."""

    category_id: Optional[int] = None
    category_name: str
    color: str
    total_minutes: int
    percentage: float


class WeeklyTrendResponse(BaseModel):
    """Weekly trend data."""

    week_start: str
    week_end: str
    total_usage_minutes: int
    avg_daily_usage: float
    change_from_previous: Optional[float] = None


class AppRankingItem(BaseModel):
    """App ranking item."""

    app_name: str
    total_minutes: int
    total_notifications: int
    total_opens: int
    category_name: Optional[str] = None


class DayOfWeekStats(BaseModel):
    """Statistics for a day of week."""

    average: float
    total: float
    max: float
    min: float
    count: int


class DayOfWeekAnalysis(BaseModel):
    """Day of week analysis response."""

    monday: Optional[DayOfWeekStats] = None
    tuesday: Optional[DayOfWeekStats] = None
    wednesday: Optional[DayOfWeekStats] = None
    thursday: Optional[DayOfWeekStats] = None
    friday: Optional[DayOfWeekStats] = None
    saturday: Optional[DayOfWeekStats] = None
    sunday: Optional[DayOfWeekStats] = None


class PeriodComparisonResponse(BaseModel):
    """Period comparison response."""

    period1_start: str
    period1_end: str
    period1_total_minutes: int
    period1_avg_daily: float
    period2_start: str
    period2_end: str
    period2_total_minutes: int
    period2_avg_daily: float
    total_minutes_change_pct: Optional[float] = None
    avg_daily_change_pct: Optional[float] = None
