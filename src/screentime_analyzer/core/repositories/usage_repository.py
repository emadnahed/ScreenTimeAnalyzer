"""Repository for app usage data operations."""

from __future__ import annotations

import logging
from datetime import date, datetime
from typing import Any, Optional

from screentime_analyzer.core.models import AppUsage, DailyStats, ImportSource
from screentime_analyzer.core.repositories.base import BaseRepository
from screentime_analyzer.infrastructure.database.connection import DatabaseManager
from screentime_analyzer.infrastructure.database.schema import QUERIES

logger = logging.getLogger(__name__)


class UsageRepository(BaseRepository[AppUsage]):
    """Repository for managing app usage records."""

    def __init__(self, db_manager: Optional[DatabaseManager] = None) -> None:
        super().__init__(db_manager)

    @property
    def table_name(self) -> str:
        return "app_usage"

    def _row_to_model(self, row: Any) -> AppUsage:
        """Convert database row to AppUsage model."""
        usage_date = row["usage_date"]
        if isinstance(usage_date, str):
            usage_date = datetime.strptime(usage_date, "%Y-%m-%d")
        elif isinstance(usage_date, date) and not isinstance(usage_date, datetime):
            usage_date = datetime.combine(usage_date, datetime.min.time())

        created_at = row["created_at"]
        if isinstance(created_at, str):
            created_at = datetime.fromisoformat(created_at)

        return AppUsage(
            id=row["id"],
            app_name=row["app_name"],
            category_id=row["category_id"],
            usage_date=usage_date,
            usage_minutes=row["usage_minutes"],
            notifications=row["notifications"],
            times_opened=row["times_opened"],
            source=ImportSource(row["source"]),
            created_at=created_at,
            category_name=row["category_name"] if "category_name" in row.keys() else None,
        )

    def _model_to_row(self, model: AppUsage) -> dict[str, Any]:
        """Convert AppUsage model to database row dict."""
        return {
            "app_name": model.app_name,
            "category_id": model.category_id,
            "usage_date": model.usage_date.strftime("%Y-%m-%d"),
            "usage_minutes": model.usage_minutes,
            "notifications": model.notifications,
            "times_opened": model.times_opened,
            "source": model.source.value,
        }

    def create(self, usage: AppUsage) -> AppUsage:
        """Create a new usage record."""
        row_data = self._model_to_row(usage)
        query = """
            INSERT INTO app_usage (app_name, category_id, usage_date, usage_minutes,
                                   notifications, times_opened, source)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        cursor = self._db.execute(
            query,
            (
                row_data["app_name"],
                row_data["category_id"],
                row_data["usage_date"],
                row_data["usage_minutes"],
                row_data["notifications"],
                row_data["times_opened"],
                row_data["source"],
            ),
        )
        usage.id = cursor.lastrowid
        logger.debug(f"Created usage record: {usage.app_name} on {usage.usage_date}")
        return usage

    def update(self, usage: AppUsage) -> AppUsage:
        """Update an existing usage record."""
        if usage.id is None:
            raise ValueError("Cannot update usage record without ID")

        row_data = self._model_to_row(usage)
        query = """
            UPDATE app_usage
            SET app_name = ?, category_id = ?, usage_date = ?, usage_minutes = ?,
                notifications = ?, times_opened = ?, source = ?
            WHERE id = ?
        """
        self._db.execute(
            query,
            (
                row_data["app_name"],
                row_data["category_id"],
                row_data["usage_date"],
                row_data["usage_minutes"],
                row_data["notifications"],
                row_data["times_opened"],
                row_data["source"],
                usage.id,
            ),
        )
        logger.debug(f"Updated usage record: {usage.id}")
        return usage

    def upsert(self, usage: AppUsage) -> AppUsage:
        """Insert or update a usage record based on app_name and usage_date."""
        row_data = self._model_to_row(usage)
        query = """
            INSERT INTO app_usage (app_name, category_id, usage_date, usage_minutes,
                                   notifications, times_opened, source)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(app_name, usage_date) DO UPDATE SET
                usage_minutes = excluded.usage_minutes,
                notifications = excluded.notifications,
                times_opened = excluded.times_opened,
                category_id = COALESCE(excluded.category_id, app_usage.category_id),
                source = excluded.source
        """
        cursor = self._db.execute(
            query,
            (
                row_data["app_name"],
                row_data["category_id"],
                row_data["usage_date"],
                row_data["usage_minutes"],
                row_data["notifications"],
                row_data["times_opened"],
                row_data["source"],
            ),
        )
        usage.id = cursor.lastrowid
        return usage

    def bulk_upsert(self, usages: list[AppUsage]) -> int:
        """Bulk insert or update usage records."""
        if not usages:
            return 0

        query = """
            INSERT INTO app_usage (app_name, category_id, usage_date, usage_minutes,
                                   notifications, times_opened, source)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(app_name, usage_date) DO UPDATE SET
                usage_minutes = excluded.usage_minutes,
                notifications = excluded.notifications,
                times_opened = excluded.times_opened,
                category_id = COALESCE(excluded.category_id, app_usage.category_id),
                source = excluded.source
        """
        params_list = []
        for usage in usages:
            row_data = self._model_to_row(usage)
            params_list.append(
                (
                    row_data["app_name"],
                    row_data["category_id"],
                    row_data["usage_date"],
                    row_data["usage_minutes"],
                    row_data["notifications"],
                    row_data["times_opened"],
                    row_data["source"],
                )
            )

        cursor = self._db.executemany(query, params_list)
        logger.info(f"Bulk upserted {cursor.rowcount} usage records")
        return cursor.rowcount

    def get_by_date_range(
        self,
        start_date: datetime,
        end_date: datetime,
        app_name: Optional[str] = None,
        category_id: Optional[int] = None,
    ) -> list[AppUsage]:
        """Get usage records within a date range."""
        query = QUERIES["get_usage_by_date_range"]
        params: list[Any] = [start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d")]

        if app_name:
            query = query.replace("WHERE", "WHERE u.app_name = ? AND")
            params.insert(0, app_name)

        if category_id:
            query = query.replace("WHERE", "WHERE u.category_id = ? AND")
            params.insert(0, category_id)

        rows = self._db.fetch_all(query, tuple(params))
        return [self._row_to_model(row) for row in rows]

    def get_by_app(self, app_name: str) -> list[AppUsage]:
        """Get all usage records for a specific app."""
        rows = self._db.fetch_all(QUERIES["get_usage_by_app"], (app_name,))
        return [self._row_to_model(row) for row in rows]

    def get_daily_totals(self, start_date: datetime, end_date: datetime) -> list[DailyStats]:
        """Get aggregated daily statistics."""
        rows = self._db.fetch_all(
            QUERIES["get_daily_totals"],
            (start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d")),
        )

        result = []
        for row in rows:
            stat_date = row["usage_date"]
            if isinstance(stat_date, str):
                stat_date = datetime.strptime(stat_date, "%Y-%m-%d")

            result.append(
                DailyStats(
                    date=stat_date,
                    total_usage_minutes=row["total_minutes"],
                    total_notifications=row["total_notifications"],
                    total_times_opened=row["total_opens"],
                    app_count=row["app_count"],
                )
            )
        return result

    def get_app_totals(
        self, start_date: datetime, end_date: datetime
    ) -> list[dict[str, Any]]:
        """Get aggregated totals by app."""
        rows = self._db.fetch_all(
            QUERIES["get_app_totals"],
            (start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d")),
        )
        return [
            {
                "app_name": row["app_name"],
                "total_minutes": row["total_minutes"],
                "total_notifications": row["total_notifications"],
                "total_opens": row["total_opens"],
                "day_count": row["day_count"],
            }
            for row in rows
        ]

    def get_category_totals(
        self, start_date: datetime, end_date: datetime
    ) -> list[dict[str, Any]]:
        """Get aggregated totals by category."""
        rows = self._db.fetch_all(
            QUERIES["get_category_totals"],
            (start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d")),
        )
        return [
            {
                "category_id": row["id"],
                "category_name": row["name"],
                "color": row["color"],
                "total_minutes": row["total_minutes"],
                "total_notifications": row["total_notifications"],
                "total_opens": row["total_opens"],
            }
            for row in rows
        ]

    def get_unique_apps(self) -> list[str]:
        """Get list of unique app names."""
        query = "SELECT DISTINCT app_name FROM app_usage ORDER BY app_name"
        rows = self._db.fetch_all(query)
        return [row["app_name"] for row in rows]

    def get_by_app_and_date(self, app_name: str, target_date: datetime) -> Optional[AppUsage]:
        """Get usage record for a specific app and date."""
        query = """
            SELECT u.*, c.name as category_name
            FROM app_usage u
            LEFT JOIN categories c ON u.category_id = c.id
            WHERE u.app_name = ? AND u.usage_date = ?
        """
        row = self._db.fetch_one(query, (app_name, target_date.strftime("%Y-%m-%d")))
        if row:
            return self._row_to_model(row)
        return None

    def get_date_range(self) -> tuple[Optional[datetime], Optional[datetime]]:
        """Get the min and max dates in the usage data."""
        query = "SELECT MIN(usage_date) as min_date, MAX(usage_date) as max_date FROM app_usage"
        row = self._db.fetch_one(query)
        if row and row["min_date"] and row["max_date"]:
            min_date = row["min_date"]
            max_date = row["max_date"]
            if isinstance(min_date, str):
                min_date = datetime.strptime(min_date, "%Y-%m-%d")
            if isinstance(max_date, str):
                max_date = datetime.strptime(max_date, "%Y-%m-%d")
            return min_date, max_date
        return None, None

    def get_usage_for_date(self, target_date: datetime, app_name: Optional[str] = None) -> int:
        """Get total usage minutes for a specific date, optionally filtered by app."""
        if app_name:
            query = """
                SELECT COALESCE(SUM(usage_minutes), 0) as total
                FROM app_usage
                WHERE usage_date = ? AND app_name = ?
            """
            result = self._db.fetch_one(query, (target_date.strftime("%Y-%m-%d"), app_name))
        else:
            query = """
                SELECT COALESCE(SUM(usage_minutes), 0) as total
                FROM app_usage
                WHERE usage_date = ?
            """
            result = self._db.fetch_one(query, (target_date.strftime("%Y-%m-%d"),))

        return result["total"] if result else 0

    def delete_by_date_range(self, start_date: datetime, end_date: datetime) -> int:
        """Delete all usage records within a date range."""
        query = "DELETE FROM app_usage WHERE usage_date BETWEEN ? AND ?"
        cursor = self._db.execute(
            query,
            (start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d")),
        )
        logger.info(f"Deleted {cursor.rowcount} usage records")
        return cursor.rowcount
