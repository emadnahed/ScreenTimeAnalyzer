"""Base repository class with common database operations."""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Any, Generic, Optional, TypeVar

from screentime_analyzer.infrastructure.database.connection import DatabaseManager

logger = logging.getLogger(__name__)

T = TypeVar("T")


class BaseRepository(ABC, Generic[T]):
    """Abstract base class for repositories."""

    def __init__(self, db_manager: Optional[DatabaseManager] = None) -> None:
        """Initialize repository with database manager."""
        self._db = db_manager or DatabaseManager()

    @property
    @abstractmethod
    def table_name(self) -> str:
        """Return the table name for this repository."""
        pass

    @abstractmethod
    def _row_to_model(self, row: Any) -> T:
        """Convert a database row to a model instance."""
        pass

    @abstractmethod
    def _model_to_row(self, model: T) -> dict[str, Any]:
        """Convert a model instance to a database row dict."""
        pass

    def get_by_id(self, id: int) -> Optional[T]:
        """Get a record by ID."""
        query = f"SELECT * FROM {self.table_name} WHERE id = ?"
        row = self._db.fetch_one(query, (id,))
        return self._row_to_model(row) if row else None

    def get_all(self) -> list[T]:
        """Get all records."""
        query = f"SELECT * FROM {self.table_name}"
        rows = self._db.fetch_all(query)
        return [self._row_to_model(row) for row in rows]

    def delete(self, id: int) -> bool:
        """Delete a record by ID."""
        query = f"DELETE FROM {self.table_name} WHERE id = ?"
        cursor = self._db.execute(query, (id,))
        return cursor.rowcount > 0

    def count(self) -> int:
        """Count all records."""
        query = f"SELECT COUNT(*) as count FROM {self.table_name}"
        result = self._db.fetch_one(query)
        return result["count"] if result else 0

    def exists(self, id: int) -> bool:
        """Check if a record exists."""
        query = f"SELECT 1 FROM {self.table_name} WHERE id = ? LIMIT 1"
        result = self._db.fetch_one(query, (id,))
        return result is not None
