"""Analytics service for screen time data analysis."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Optional

import numpy as np
import pandas as pd

from screentime_analyzer.core.models import DailyStats, WeeklyTrend
from screentime_analyzer.core.repositories import UsageRepository
from screentime_analyzer.infrastructure.database import DatabaseManager

logger = logging.getLogger(__name__)


@dataclass
class CorrelationResult:
    """Result of correlation analysis."""

    variable1: str
    variable2: str
    correlation: float
    p_value: Optional[float] = None
    sample_size: int = 0

    @property
    def strength(self) -> str:
        """Return correlation strength description."""
        abs_corr = abs(self.correlation)
        if abs_corr >= 0.7:
            return "strong"
        elif abs_corr >= 0.4:
            return "moderate"
        elif abs_corr >= 0.2:
            return "weak"
        return "very weak"

    @property
    def direction(self) -> str:
        """Return correlation direction."""
        if self.correlation > 0:
            return "positive"
        elif self.correlation < 0:
            return "negative"
        return "none"


@dataclass
class UsageSummary:
    """Summary statistics for usage data."""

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


class AnalyticsService:
    """Service for analyzing screen time data."""

    def __init__(
        self,
        db_manager: Optional[DatabaseManager] = None,
        usage_repo: Optional[UsageRepository] = None,
    ) -> None:
        """Initialize analytics service."""
        self._db = db_manager or DatabaseManager()
        self._usage_repo = usage_repo or UsageRepository(self._db)

    def get_usage_summary(
        self, start_date: datetime, end_date: datetime
    ) -> UsageSummary:
        """Get comprehensive usage summary for a date range."""
        usages = self._usage_repo.get_by_date_range(start_date, end_date)

        if not usages:
            return UsageSummary()

        total_minutes = sum(u.usage_minutes for u in usages)
        total_notifications = sum(u.notifications for u in usages)
        total_opens = sum(u.times_opened for u in usages)

        unique_apps = list(set(u.app_name for u in usages))
        unique_days = len(set(u.usage_date.date() for u in usages))

        # Calculate per-app totals
        app_totals: dict[str, int] = {}
        for u in usages:
            app_totals[u.app_name] = app_totals.get(u.app_name, 0) + u.usage_minutes

        sorted_apps = sorted(app_totals.items(), key=lambda x: x[1], reverse=True)
        most_used = sorted_apps[0] if sorted_apps else (None, 0)
        least_used = sorted_apps[-1] if sorted_apps else (None, 0)

        return UsageSummary(
            total_minutes=total_minutes,
            total_hours=total_minutes / 60.0,
            avg_daily_minutes=total_minutes / max(unique_days, 1),
            total_notifications=total_notifications,
            total_opens=total_opens,
            unique_apps=len(unique_apps),
            unique_days=unique_days,
            most_used_app=most_used[0],
            most_used_app_minutes=most_used[1],
            least_used_app=least_used[0],
            least_used_app_minutes=least_used[1],
            notifications_per_minute=total_notifications / max(total_minutes, 1),
        )

    def get_daily_stats(
        self, start_date: datetime, end_date: datetime
    ) -> list[DailyStats]:
        """Get daily statistics for a date range."""
        return self._usage_repo.get_daily_totals(start_date, end_date)

    def get_weekly_trends(
        self, start_date: datetime, end_date: datetime
    ) -> list[WeeklyTrend]:
        """Calculate weekly trends with week-over-week comparison."""
        daily_stats = self._usage_repo.get_daily_totals(start_date, end_date)

        if not daily_stats:
            return []

        # Group by week
        df = pd.DataFrame([
            {
                "date": stat.date,
                "usage": stat.total_usage_minutes,
            }
            for stat in daily_stats
        ])
        df["week_start"] = df["date"].apply(
            lambda d: d - timedelta(days=d.weekday())
        )

        weekly = df.groupby("week_start").agg({
            "usage": ["sum", "mean", "count"],
            "date": "max",
        }).reset_index()
        weekly.columns = ["week_start", "total", "avg", "days", "week_end"]

        # Calculate trends
        trends = []
        prev_total: Optional[int] = None

        for _, row in weekly.iterrows():
            change = None
            if prev_total is not None and prev_total > 0:
                change = ((row["total"] - prev_total) / prev_total) * 100

            trends.append(WeeklyTrend(
                week_start=row["week_start"],
                week_end=row["week_end"],
                total_usage_minutes=int(row["total"]),
                avg_daily_usage=float(row["avg"]),
                change_from_previous=change,
            ))
            prev_total = row["total"]

        return trends

    def calculate_correlation(
        self,
        start_date: datetime,
        end_date: datetime,
        var1: str = "notifications",
        var2: str = "usage_minutes",
    ) -> CorrelationResult:
        """Calculate correlation between two variables."""
        usages = self._usage_repo.get_by_date_range(start_date, end_date)

        if len(usages) < 3:
            return CorrelationResult(
                variable1=var1,
                variable2=var2,
                correlation=0.0,
                sample_size=len(usages),
            )

        # Extract data
        data1 = []
        data2 = []
        for u in usages:
            if var1 == "notifications":
                data1.append(u.notifications)
            elif var1 == "times_opened":
                data1.append(u.times_opened)
            else:
                data1.append(u.usage_minutes)

            if var2 == "notifications":
                data2.append(u.notifications)
            elif var2 == "times_opened":
                data2.append(u.times_opened)
            else:
                data2.append(u.usage_minutes)

        # Calculate correlation
        if np.std(data1) == 0 or np.std(data2) == 0:
            correlation = 0.0
        else:
            correlation = float(np.corrcoef(data1, data2)[0, 1])

        return CorrelationResult(
            variable1=var1,
            variable2=var2,
            correlation=correlation,
            sample_size=len(usages),
        )

    def get_app_rankings(
        self,
        start_date: datetime,
        end_date: datetime,
        metric: str = "usage_minutes",
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        """Get app rankings by a specific metric."""
        app_totals = self._usage_repo.get_app_totals(start_date, end_date)

        metric_key = {
            "usage_minutes": "total_minutes",
            "notifications": "total_notifications",
            "times_opened": "total_opens",
        }.get(metric, "total_minutes")

        sorted_apps = sorted(
            app_totals,
            key=lambda x: x[metric_key],
            reverse=True,
        )

        return sorted_apps[:limit]

    def get_category_breakdown(
        self, start_date: datetime, end_date: datetime
    ) -> list[dict[str, Any]]:
        """Get usage breakdown by category."""
        return self._usage_repo.get_category_totals(start_date, end_date)

    def get_hourly_distribution(
        self,
        start_date: datetime,
        end_date: datetime,
    ) -> dict[int, int]:
        """Get usage distribution by hour of day.

        Note: This requires hourly data which may not be available in basic CSV imports.
        Returns empty dict if no hourly data is available.
        """
        # For now, return empty as basic data doesn't have hourly info
        # This would be populated with iOS/Android detailed imports
        return {}

    def get_day_of_week_analysis(
        self, start_date: datetime, end_date: datetime
    ) -> dict[str, dict[str, float]]:
        """Analyze usage patterns by day of week."""
        daily_stats = self._usage_repo.get_daily_totals(start_date, end_date)

        if not daily_stats:
            return {}

        day_data: dict[int, list[int]] = {i: [] for i in range(7)}
        for stat in daily_stats:
            day_of_week = stat.date.weekday()
            day_data[day_of_week].append(stat.total_usage_minutes)

        day_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

        result = {}
        for day_idx, values in day_data.items():
            if values:
                result[day_names[day_idx]] = {
                    "average": float(np.mean(values)),
                    "total": float(sum(values)),
                    "max": float(max(values)),
                    "min": float(min(values)),
                    "count": len(values),
                }

        return result

    def compare_periods(
        self,
        period1_start: datetime,
        period1_end: datetime,
        period2_start: datetime,
        period2_end: datetime,
    ) -> dict[str, Any]:
        """Compare usage between two time periods."""
        summary1 = self.get_usage_summary(period1_start, period1_end)
        summary2 = self.get_usage_summary(period2_start, period2_end)

        def calc_change(old: float, new: float) -> Optional[float]:
            if old == 0:
                return None
            return ((new - old) / old) * 100

        return {
            "period1": {
                "start": period1_start,
                "end": period1_end,
                "total_minutes": summary1.total_minutes,
                "avg_daily": summary1.avg_daily_minutes,
            },
            "period2": {
                "start": period2_start,
                "end": period2_end,
                "total_minutes": summary2.total_minutes,
                "avg_daily": summary2.avg_daily_minutes,
            },
            "changes": {
                "total_minutes_pct": calc_change(
                    summary1.total_minutes, summary2.total_minutes
                ),
                "avg_daily_pct": calc_change(
                    summary1.avg_daily_minutes, summary2.avg_daily_minutes
                ),
                "notifications_pct": calc_change(
                    summary1.total_notifications, summary2.total_notifications
                ),
            },
        }

    def predict_weekly_usage(
        self, reference_date: datetime, weeks_to_predict: int = 4
    ) -> list[dict[str, Any]]:
        """Simple prediction of future weekly usage based on historical trends.

        Uses a simple moving average approach.
        """
        # Get last 8 weeks of data
        end_date = reference_date
        start_date = reference_date - timedelta(weeks=8)
        trends = self.get_weekly_trends(start_date, end_date)

        if len(trends) < 2:
            return []

        # Calculate moving average of last 4 weeks
        recent_totals = [t.total_usage_minutes for t in trends[-4:]]
        avg_weekly = sum(recent_totals) / len(recent_totals)

        # Calculate trend (average change)
        changes = []
        for i in range(1, len(trends)):
            if trends[i - 1].total_usage_minutes > 0:
                change = (
                    (trends[i].total_usage_minutes - trends[i - 1].total_usage_minutes)
                    / trends[i - 1].total_usage_minutes
                )
                changes.append(change)

        avg_change = sum(changes) / len(changes) if changes else 0

        # Generate predictions
        predictions = []
        current = avg_weekly
        for i in range(weeks_to_predict):
            week_start = reference_date + timedelta(weeks=i + 1)
            current = current * (1 + avg_change)
            predictions.append({
                "week_start": week_start,
                "predicted_minutes": int(current),
                "confidence": "low" if i > 1 else "medium",
            })

        return predictions

    def export_analytics_data(
        self, start_date: datetime, end_date: datetime
    ) -> pd.DataFrame:
        """Export analytics data as a pandas DataFrame for further analysis."""
        usages = self._usage_repo.get_by_date_range(start_date, end_date)

        if not usages:
            return pd.DataFrame()

        data = [
            {
                "date": u.usage_date,
                "app_name": u.app_name,
                "category": u.category_name,
                "usage_minutes": u.usage_minutes,
                "notifications": u.notifications,
                "times_opened": u.times_opened,
            }
            for u in usages
        ]

        return pd.DataFrame(data)
