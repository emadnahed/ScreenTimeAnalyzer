"""Goal service for managing usage goals and tracking progress."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Optional

from screentime_analyzer.core.models import Goal, GoalPeriod, GoalProgressLog, GoalType
from screentime_analyzer.core.repositories import (
    CategoryRepository,
    GoalProgressLogRepository,
    GoalRepository,
    UsageRepository,
)
from screentime_analyzer.infrastructure.database import DatabaseManager
from screentime_analyzer.utils.exceptions import (
    GoalLimitExceededError,
    InvalidGoalConfigurationError,
    RecordNotFoundError,
)

logger = logging.getLogger(__name__)


class GoalService:
    """Service for managing screen time goals."""

    def __init__(
        self,
        db_manager: Optional[DatabaseManager] = None,
        goal_repo: Optional[GoalRepository] = None,
        progress_repo: Optional[GoalProgressLogRepository] = None,
        usage_repo: Optional[UsageRepository] = None,
        category_repo: Optional[CategoryRepository] = None,
    ) -> None:
        """Initialize goal service."""
        self._db = db_manager or DatabaseManager()
        self._goal_repo = goal_repo or GoalRepository(self._db)
        self._progress_repo = progress_repo or GoalProgressLogRepository(self._db)
        self._usage_repo = usage_repo or UsageRepository(self._db)
        self._category_repo = category_repo or CategoryRepository(self._db)

    def create_goal(
        self,
        name: str,
        target_minutes: int,
        goal_type: GoalType = GoalType.APP,
        period: GoalPeriod = GoalPeriod.DAILY,
        app_name: Optional[str] = None,
        category_id: Optional[int] = None,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
    ) -> Goal:
        """Create a new usage goal."""
        # Validate inputs
        if not name or not name.strip():
            raise InvalidGoalConfigurationError("Goal name cannot be empty")

        if target_minutes <= 0:
            raise InvalidGoalConfigurationError("Target minutes must be positive")

        if goal_type == GoalType.APP and not app_name:
            raise InvalidGoalConfigurationError("App name is required for app-type goals")

        if goal_type == GoalType.CATEGORY:
            if not category_id:
                raise InvalidGoalConfigurationError("Category ID is required for category-type goals")
            # Verify category exists
            category = self._category_repo.get_by_id(category_id)
            if not category:
                raise RecordNotFoundError("Category", category_id)

        # Validate time range if provided
        if start_time and end_time:
            try:
                start = datetime.strptime(start_time, "%H:%M")
                end = datetime.strptime(end_time, "%H:%M")
                if start >= end:
                    raise InvalidGoalConfigurationError("Start time must be before end time")
            except ValueError:
                raise InvalidGoalConfigurationError("Invalid time format (use HH:MM)")

        goal = Goal(
            name=name.strip(),
            goal_type=goal_type,
            period=period,
            target_minutes=target_minutes,
            app_name=app_name,
            category_id=category_id,
            start_time=start_time,
            end_time=end_time,
            is_active=True,
        )

        created = self._goal_repo.create(goal)
        logger.info(f"Created goal: {created.name} ({created.target_minutes} min/{created.period.value})")
        return created

    def update_goal(
        self,
        goal_id: int,
        name: Optional[str] = None,
        target_minutes: Optional[int] = None,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
        is_active: Optional[bool] = None,
    ) -> Goal:
        """Update an existing goal."""
        goal = self._goal_repo.get_by_id(goal_id)
        if not goal:
            raise RecordNotFoundError("Goal", goal_id)

        if name is not None:
            if not name.strip():
                raise InvalidGoalConfigurationError("Goal name cannot be empty")
            goal.name = name.strip()

        if target_minutes is not None:
            if target_minutes <= 0:
                raise InvalidGoalConfigurationError("Target minutes must be positive")
            goal.target_minutes = target_minutes

        if start_time is not None:
            goal.start_time = start_time

        if end_time is not None:
            goal.end_time = end_time

        if is_active is not None:
            goal.is_active = is_active

        return self._goal_repo.update(goal)

    def delete_goal(self, goal_id: int) -> bool:
        """Delete a goal."""
        goal = self._goal_repo.get_by_id(goal_id)
        if not goal:
            raise RecordNotFoundError("Goal", goal_id)

        return self._goal_repo.delete(goal_id)

    def get_goal(self, goal_id: int) -> Optional[Goal]:
        """Get a goal by ID."""
        return self._goal_repo.get_by_id(goal_id)

    def get_all_goals(self, active_only: bool = True) -> list[Goal]:
        """Get all goals."""
        if active_only:
            return self._goal_repo.get_active_goals()
        return self._goal_repo.get_all()

    def get_goals_with_progress(self, target_date: Optional[datetime] = None) -> list[Goal]:
        """Get all active goals with current progress for a specific date."""
        target_date = target_date or datetime.now()
        return self._goal_repo.get_goals_with_progress(target_date)

    def get_goal_progress(self, goal_id: int, target_date: Optional[datetime] = None) -> Goal:
        """Get a specific goal with its current progress."""
        target_date = target_date or datetime.now()
        goal = self._goal_repo.get_goal_with_progress(goal_id, target_date)
        if not goal:
            raise RecordNotFoundError("Goal", goal_id)
        return goal

    def check_goals(self, target_date: Optional[datetime] = None) -> list[Goal]:
        """Check all active goals and return those that are exceeded or at warning level.

        This method is called periodically to check goal status and trigger notifications.
        """
        target_date = target_date or datetime.now()
        goals = self.get_goals_with_progress(target_date)

        alerts = []
        for goal in goals:
            if goal.is_exceeded or goal.is_warning:
                alerts.append(goal)
                # Log progress
                self._log_goal_progress(goal, target_date)

        return alerts

    def _log_goal_progress(self, goal: Goal, target_date: datetime) -> None:
        """Log goal progress for historical tracking."""
        if goal.id is None:
            return

        log = GoalProgressLog(
            goal_id=goal.id,
            log_date=target_date,
            target_minutes=goal.target_minutes,
            actual_minutes=goal.current_progress,
            was_exceeded=goal.is_exceeded,
        )
        self._progress_repo.log_progress(log)

    def get_goal_history(
        self,
        goal_id: int,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> list[GoalProgressLog]:
        """Get progress history for a goal."""
        if not start_date:
            start_date = datetime.now() - timedelta(days=30)
        if not end_date:
            end_date = datetime.now()

        return self._progress_repo.get_by_goal(goal_id, start_date, end_date)

    def get_goal_adherence_rate(
        self,
        goal_id: int,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> float:
        """Get the adherence rate for a goal (percentage of days not exceeded)."""
        if not start_date:
            start_date = datetime.now() - timedelta(days=30)
        if not end_date:
            end_date = datetime.now()

        return self._progress_repo.get_adherence_rate(goal_id, start_date, end_date)

    def deactivate_goal(self, goal_id: int) -> bool:
        """Deactivate a goal."""
        return self._goal_repo.deactivate(goal_id)

    def activate_goal(self, goal_id: int) -> bool:
        """Activate a goal."""
        return self._goal_repo.activate(goal_id)

    def get_goals_for_app(self, app_name: str) -> list[Goal]:
        """Get all goals for a specific app."""
        return self._goal_repo.get_by_app(app_name)

    def get_goals_for_category(self, category_id: int) -> list[Goal]:
        """Get all goals for a specific category."""
        return self._goal_repo.get_by_category(category_id)

    def suggest_goal_target(self, app_name: Optional[str] = None, category_id: Optional[int] = None) -> int:
        """Suggest a goal target based on historical usage.

        Returns a suggested target (80% of average daily usage).
        """
        end_date = datetime.now()
        start_date = end_date - timedelta(days=14)

        if app_name:
            usages = self._usage_repo.get_by_app(app_name)
            usages = [u for u in usages if start_date <= u.usage_date <= end_date]
        elif category_id:
            usages = self._usage_repo.get_by_date_range(start_date, end_date, category_id=category_id)
        else:
            usages = self._usage_repo.get_by_date_range(start_date, end_date)

        if not usages:
            return 60  # Default 1 hour

        # Group by date and sum
        daily_totals: dict[str, int] = {}
        for u in usages:
            date_key = u.usage_date.strftime("%Y-%m-%d")
            daily_totals[date_key] = daily_totals.get(date_key, 0) + u.usage_minutes

        if not daily_totals:
            return 60

        avg_daily = sum(daily_totals.values()) / len(daily_totals)

        # Suggest 80% of average (reduction target)
        suggested = int(avg_daily * 0.8)

        # Round to nearest 5 minutes
        suggested = max(5, round(suggested / 5) * 5)

        return suggested

    def get_exceeded_goals_for_notification(self, target_date: Optional[datetime] = None) -> list[tuple[Goal, str]]:
        """Get goals that need notifications.

        Returns list of (goal, notification_type) where notification_type is 'warning' or 'exceeded'.
        """
        target_date = target_date or datetime.now()
        goals = self.get_goals_with_progress(target_date)

        notifications = []
        for goal in goals:
            if goal.is_exceeded:
                notifications.append((goal, "exceeded"))
            elif goal.is_warning:
                notifications.append((goal, "warning"))

        return notifications
