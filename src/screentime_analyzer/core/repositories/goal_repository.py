"""Repository for goal operations."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Optional

from screentime_analyzer.core.models import Goal, GoalPeriod, GoalProgressLog, GoalType
from screentime_analyzer.core.repositories.base import BaseRepository
from screentime_analyzer.infrastructure.database.connection import DatabaseManager
from screentime_analyzer.infrastructure.database.schema import QUERIES

logger = logging.getLogger(__name__)


class GoalRepository(BaseRepository[Goal]):
    """Repository for managing goals."""

    def __init__(self, db_manager: Optional[DatabaseManager] = None) -> None:
        super().__init__(db_manager)

    @property
    def table_name(self) -> str:
        return "goals"

    def _row_to_model(self, row: Any) -> Goal:
        """Convert database row to Goal model."""
        created_at = row["created_at"]
        if isinstance(created_at, str):
            created_at = datetime.fromisoformat(created_at)

        return Goal(
            id=row["id"],
            name=row["name"],
            goal_type=GoalType(row["goal_type"]),
            period=GoalPeriod(row["period"]),
            target_minutes=row["target_minutes"],
            app_name=row["app_name"],
            category_id=row["category_id"],
            start_time=row["start_time"],
            end_time=row["end_time"],
            is_active=bool(row["is_active"]),
            created_at=created_at,
            category_name=row["category_name"] if "category_name" in row.keys() else None,
            current_progress=row["current_progress"] if "current_progress" in row.keys() else 0,
        )

    def _model_to_row(self, model: Goal) -> dict[str, Any]:
        """Convert Goal model to database row dict."""
        return {
            "name": model.name,
            "goal_type": model.goal_type.value,
            "period": model.period.value,
            "target_minutes": model.target_minutes,
            "app_name": model.app_name,
            "category_id": model.category_id,
            "start_time": model.start_time,
            "end_time": model.end_time,
            "is_active": int(model.is_active),
        }

    def create(self, goal: Goal) -> Goal:
        """Create a new goal."""
        row_data = self._model_to_row(goal)
        query = """
            INSERT INTO goals (name, goal_type, period, target_minutes, app_name,
                              category_id, start_time, end_time, is_active)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        cursor = self._db.execute(
            query,
            (
                row_data["name"],
                row_data["goal_type"],
                row_data["period"],
                row_data["target_minutes"],
                row_data["app_name"],
                row_data["category_id"],
                row_data["start_time"],
                row_data["end_time"],
                row_data["is_active"],
            ),
        )
        goal.id = cursor.lastrowid
        logger.debug(f"Created goal: {goal.name}")
        return goal

    def update(self, goal: Goal) -> Goal:
        """Update an existing goal."""
        if goal.id is None:
            raise ValueError("Cannot update goal without ID")

        row_data = self._model_to_row(goal)
        query = """
            UPDATE goals
            SET name = ?, goal_type = ?, period = ?, target_minutes = ?, app_name = ?,
                category_id = ?, start_time = ?, end_time = ?, is_active = ?
            WHERE id = ?
        """
        self._db.execute(
            query,
            (
                row_data["name"],
                row_data["goal_type"],
                row_data["period"],
                row_data["target_minutes"],
                row_data["app_name"],
                row_data["category_id"],
                row_data["start_time"],
                row_data["end_time"],
                row_data["is_active"],
                goal.id,
            ),
        )
        logger.debug(f"Updated goal: {goal.id}")
        return goal

    def get_active_goals(self) -> list[Goal]:
        """Get all active goals."""
        rows = self._db.fetch_all(QUERIES["get_active_goals"])
        return [self._row_to_model(row) for row in rows]

    def get_goals_with_progress(self, target_date: datetime) -> list[Goal]:
        """Get all active goals with current progress for a specific date."""
        rows = self._db.fetch_all(
            QUERIES["get_all_goals_progress"],
            (target_date.strftime("%Y-%m-%d"),),
        )
        return [self._row_to_model(row) for row in rows]

    def get_goal_with_progress(self, goal_id: int, target_date: datetime) -> Optional[Goal]:
        """Get a specific goal with its current progress."""
        row = self._db.fetch_one(
            QUERIES["get_goal_progress"],
            (target_date.strftime("%Y-%m-%d"), goal_id),
        )
        return self._row_to_model(row) if row else None

    def get_by_app(self, app_name: str) -> list[Goal]:
        """Get all goals for a specific app."""
        query = """
            SELECT g.*, c.name as category_name
            FROM goals g
            LEFT JOIN categories c ON g.category_id = c.id
            WHERE g.app_name = ?
            ORDER BY g.created_at DESC
        """
        rows = self._db.fetch_all(query, (app_name,))
        return [self._row_to_model(row) for row in rows]

    def get_by_category(self, category_id: int) -> list[Goal]:
        """Get all goals for a specific category."""
        query = """
            SELECT g.*, c.name as category_name
            FROM goals g
            LEFT JOIN categories c ON g.category_id = c.id
            WHERE g.category_id = ?
            ORDER BY g.created_at DESC
        """
        rows = self._db.fetch_all(query, (category_id,))
        return [self._row_to_model(row) for row in rows]

    def deactivate(self, goal_id: int) -> bool:
        """Deactivate a goal."""
        query = "UPDATE goals SET is_active = 0 WHERE id = ?"
        cursor = self._db.execute(query, (goal_id,))
        return cursor.rowcount > 0

    def activate(self, goal_id: int) -> bool:
        """Activate a goal."""
        query = "UPDATE goals SET is_active = 1 WHERE id = ?"
        cursor = self._db.execute(query, (goal_id,))
        return cursor.rowcount > 0


class GoalProgressLogRepository(BaseRepository[GoalProgressLog]):
    """Repository for managing goal progress logs."""

    def __init__(self, db_manager: Optional[DatabaseManager] = None) -> None:
        super().__init__(db_manager)

    @property
    def table_name(self) -> str:
        return "goal_progress_log"

    def _row_to_model(self, row: Any) -> GoalProgressLog:
        """Convert database row to GoalProgressLog model."""
        log_date = row["log_date"]
        if isinstance(log_date, str):
            log_date = datetime.strptime(log_date, "%Y-%m-%d")

        return GoalProgressLog(
            id=row["id"],
            goal_id=row["goal_id"],
            log_date=log_date,
            target_minutes=row["target_minutes"],
            actual_minutes=row["actual_minutes"],
            was_exceeded=bool(row["was_exceeded"]),
        )

    def _model_to_row(self, model: GoalProgressLog) -> dict[str, Any]:
        """Convert GoalProgressLog model to database row dict."""
        return {
            "goal_id": model.goal_id,
            "log_date": model.log_date.strftime("%Y-%m-%d"),
            "target_minutes": model.target_minutes,
            "actual_minutes": model.actual_minutes,
            "was_exceeded": int(model.was_exceeded),
        }

    def log_progress(self, log: GoalProgressLog) -> GoalProgressLog:
        """Log goal progress (upsert)."""
        row_data = self._model_to_row(log)
        query = """
            INSERT INTO goal_progress_log (goal_id, log_date, target_minutes,
                                          actual_minutes, was_exceeded)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(goal_id, log_date) DO UPDATE SET
                target_minutes = excluded.target_minutes,
                actual_minutes = excluded.actual_minutes,
                was_exceeded = excluded.was_exceeded
        """
        cursor = self._db.execute(
            query,
            (
                row_data["goal_id"],
                row_data["log_date"],
                row_data["target_minutes"],
                row_data["actual_minutes"],
                row_data["was_exceeded"],
            ),
        )
        log.id = cursor.lastrowid
        return log

    def get_by_goal(
        self,
        goal_id: int,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> list[GoalProgressLog]:
        """Get progress logs for a goal within a date range."""
        if start_date and end_date:
            query = """
                SELECT * FROM goal_progress_log
                WHERE goal_id = ? AND log_date BETWEEN ? AND ?
                ORDER BY log_date DESC
            """
            rows = self._db.fetch_all(
                query,
                (goal_id, start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d")),
            )
        else:
            query = "SELECT * FROM goal_progress_log WHERE goal_id = ? ORDER BY log_date DESC"
            rows = self._db.fetch_all(query, (goal_id,))

        return [self._row_to_model(row) for row in rows]

    def get_exceeded_count(self, goal_id: int, start_date: datetime, end_date: datetime) -> int:
        """Get count of days the goal was exceeded."""
        query = """
            SELECT COUNT(*) as count
            FROM goal_progress_log
            WHERE goal_id = ? AND log_date BETWEEN ? AND ? AND was_exceeded = 1
        """
        result = self._db.fetch_one(
            query,
            (goal_id, start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d")),
        )
        return result["count"] if result else 0

    def get_adherence_rate(self, goal_id: int, start_date: datetime, end_date: datetime) -> float:
        """Get goal adherence rate (percentage of days not exceeded)."""
        total_query = """
            SELECT COUNT(*) as count
            FROM goal_progress_log
            WHERE goal_id = ? AND log_date BETWEEN ? AND ?
        """
        total = self._db.fetch_one(
            total_query,
            (goal_id, start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d")),
        )
        total_days = total["count"] if total else 0

        if total_days == 0:
            return 0.0

        exceeded = self.get_exceeded_count(goal_id, start_date, end_date)
        return ((total_days - exceeded) / total_days) * 100
