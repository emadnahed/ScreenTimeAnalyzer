"""Repository for application settings."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Optional

from screentime_analyzer.core.models import ImportHistory, ImportSource, ImportStatus, Setting
from screentime_analyzer.core.repositories.base import BaseRepository
from screentime_analyzer.infrastructure.database.connection import DatabaseManager

logger = logging.getLogger(__name__)


class SettingsRepository(BaseRepository[Setting]):
    """Repository for managing application settings."""

    def __init__(self, db_manager: Optional[DatabaseManager] = None) -> None:
        super().__init__(db_manager)

    @property
    def table_name(self) -> str:
        return "settings"

    def _row_to_model(self, row: Any) -> Setting:
        """Convert database row to Setting model."""
        updated_at = row["updated_at"]
        if isinstance(updated_at, str):
            updated_at = datetime.fromisoformat(updated_at)

        return Setting(
            key=row["key"],
            value=row["value"],
            updated_at=updated_at,
        )

    def _model_to_row(self, model: Setting) -> dict[str, Any]:
        """Convert Setting model to database row dict."""
        return {
            "key": model.key,
            "value": model.value,
        }

    def get(self, key: str, default: Optional[str] = None) -> Optional[str]:
        """Get a setting value by key."""
        query = "SELECT * FROM settings WHERE key = ?"
        row = self._db.fetch_one(query, (key,))
        if row:
            return row["value"]
        return default

    def set(self, key: str, value: str) -> Setting:
        """Set a setting value."""
        query = """
            INSERT INTO settings (key, value, updated_at)
            VALUES (?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(key) DO UPDATE SET
                value = excluded.value,
                updated_at = CURRENT_TIMESTAMP
        """
        self._db.execute(query, (key, value))
        logger.debug(f"Setting updated: {key}")
        return Setting(key=key, value=value)

    def get_all(self) -> list[Setting]:
        """Get all settings."""
        query = "SELECT * FROM settings ORDER BY key"
        rows = self._db.fetch_all(query)
        return [self._row_to_model(row) for row in rows]

    def get_as_dict(self) -> dict[str, str]:
        """Get all settings as a dictionary."""
        settings = self.get_all()
        return {s.key: s.value for s in settings}

    def delete(self, key: str) -> bool:
        """Delete a setting."""
        query = "DELETE FROM settings WHERE key = ?"
        cursor = self._db.execute(query, (key,))
        return cursor.rowcount > 0

    def get_bool(self, key: str, default: bool = False) -> bool:
        """Get a boolean setting."""
        value = self.get(key)
        if value is None:
            return default
        return value.lower() in ("true", "1", "yes", "on")

    def get_int(self, key: str, default: int = 0) -> int:
        """Get an integer setting."""
        value = self.get(key)
        if value is None:
            return default
        try:
            return int(value)
        except ValueError:
            return default

    def set_bool(self, key: str, value: bool) -> Setting:
        """Set a boolean setting."""
        return self.set(key, "true" if value else "false")

    def set_int(self, key: str, value: int) -> Setting:
        """Set an integer setting."""
        return self.set(key, str(value))


class ImportHistoryRepository(BaseRepository[ImportHistory]):
    """Repository for managing import history."""

    def __init__(self, db_manager: Optional[DatabaseManager] = None) -> None:
        super().__init__(db_manager)

    @property
    def table_name(self) -> str:
        return "import_history"

    def _row_to_model(self, row: Any) -> ImportHistory:
        """Convert database row to ImportHistory model."""
        import_date = row["import_date"]
        if isinstance(import_date, str):
            import_date = datetime.fromisoformat(import_date)

        return ImportHistory(
            id=row["id"],
            source_type=ImportSource(row["source_type"]),
            file_path=row["file_path"],
            records_imported=row["records_imported"],
            records_skipped=row["records_skipped"],
            import_date=import_date,
            status=ImportStatus(row["status"]),
            error_message=row["error_message"],
        )

    def _model_to_row(self, model: ImportHistory) -> dict[str, Any]:
        """Convert ImportHistory model to database row dict."""
        return {
            "source_type": model.source_type.value,
            "file_path": model.file_path,
            "records_imported": model.records_imported,
            "records_skipped": model.records_skipped,
            "status": model.status.value,
            "error_message": model.error_message,
        }

    def create(self, history: ImportHistory) -> ImportHistory:
        """Create a new import history record."""
        row_data = self._model_to_row(history)
        query = """
            INSERT INTO import_history (source_type, file_path, records_imported,
                                       records_skipped, status, error_message)
            VALUES (?, ?, ?, ?, ?, ?)
        """
        cursor = self._db.execute(
            query,
            (
                row_data["source_type"],
                row_data["file_path"],
                row_data["records_imported"],
                row_data["records_skipped"],
                row_data["status"],
                row_data["error_message"],
            ),
        )
        history.id = cursor.lastrowid
        logger.debug(f"Created import history: {history.file_path}")
        return history

    def get_recent(self, limit: int = 10) -> list[ImportHistory]:
        """Get recent import history."""
        query = "SELECT * FROM import_history ORDER BY import_date DESC LIMIT ?"
        rows = self._db.fetch_all(query, (limit,))
        return [self._row_to_model(row) for row in rows]

    def get_by_source(self, source_type: ImportSource) -> list[ImportHistory]:
        """Get import history by source type."""
        query = "SELECT * FROM import_history WHERE source_type = ? ORDER BY import_date DESC"
        rows = self._db.fetch_all(query, (source_type.value,))
        return [self._row_to_model(row) for row in rows]

    def get_successful_imports(self) -> list[ImportHistory]:
        """Get all successful imports."""
        query = "SELECT * FROM import_history WHERE status = 'success' ORDER BY import_date DESC"
        rows = self._db.fetch_all(query)
        return [self._row_to_model(row) for row in rows]

    def get_total_records_imported(self) -> int:
        """Get total number of records imported."""
        query = "SELECT COALESCE(SUM(records_imported), 0) as total FROM import_history"
        result = self._db.fetch_one(query)
        return result["total"] if result else 0
