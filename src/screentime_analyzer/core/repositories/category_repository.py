"""Repository for category operations."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Optional

from screentime_analyzer.core.models import AppCategoryMapping, Category
from screentime_analyzer.core.repositories.base import BaseRepository
from screentime_analyzer.infrastructure.database.connection import DatabaseManager
from screentime_analyzer.utils.exceptions import DuplicateRecordError

logger = logging.getLogger(__name__)


class CategoryRepository(BaseRepository[Category]):
    """Repository for managing categories."""

    def __init__(self, db_manager: Optional[DatabaseManager] = None) -> None:
        super().__init__(db_manager)

    @property
    def table_name(self) -> str:
        return "categories"

    def _row_to_model(self, row: Any) -> Category:
        """Convert database row to Category model."""
        created_at = row["created_at"]
        if isinstance(created_at, str):
            created_at = datetime.fromisoformat(created_at)

        return Category(
            id=row["id"],
            name=row["name"],
            color=row["color"],
            icon=row["icon"],
            is_default=bool(row["is_default"]),
            sort_order=row["sort_order"],
            created_at=created_at,
        )

    def _model_to_row(self, model: Category) -> dict[str, Any]:
        """Convert Category model to database row dict."""
        return {
            "name": model.name,
            "color": model.color,
            "icon": model.icon,
            "is_default": int(model.is_default),
            "sort_order": model.sort_order,
        }

    def create(self, category: Category) -> Category:
        """Create a new category."""
        # Check for duplicate name
        existing = self.get_by_name(category.name)
        if existing:
            raise DuplicateRecordError("Category", "name", category.name)

        row_data = self._model_to_row(category)
        query = """
            INSERT INTO categories (name, color, icon, is_default, sort_order)
            VALUES (?, ?, ?, ?, ?)
        """
        cursor = self._db.execute(
            query,
            (
                row_data["name"],
                row_data["color"],
                row_data["icon"],
                row_data["is_default"],
                row_data["sort_order"],
            ),
        )
        category.id = cursor.lastrowid
        logger.debug(f"Created category: {category.name}")
        return category

    def update(self, category: Category) -> Category:
        """Update an existing category."""
        if category.id is None:
            raise ValueError("Cannot update category without ID")

        row_data = self._model_to_row(category)
        query = """
            UPDATE categories
            SET name = ?, color = ?, icon = ?, is_default = ?, sort_order = ?
            WHERE id = ?
        """
        self._db.execute(
            query,
            (
                row_data["name"],
                row_data["color"],
                row_data["icon"],
                row_data["is_default"],
                row_data["sort_order"],
                category.id,
            ),
        )
        logger.debug(f"Updated category: {category.id}")
        return category

    def get_by_name(self, name: str) -> Optional[Category]:
        """Get a category by name."""
        query = "SELECT * FROM categories WHERE name = ?"
        row = self._db.fetch_one(query, (name,))
        return self._row_to_model(row) if row else None

    def get_all(self) -> list[Category]:
        """Get all categories ordered by sort_order."""
        query = "SELECT * FROM categories ORDER BY sort_order, name"
        rows = self._db.fetch_all(query)
        return [self._row_to_model(row) for row in rows]

    def get_defaults(self) -> list[Category]:
        """Get all default categories."""
        query = "SELECT * FROM categories WHERE is_default = 1 ORDER BY sort_order"
        rows = self._db.fetch_all(query)
        return [self._row_to_model(row) for row in rows]

    def get_category_for_app(self, app_name: str) -> Optional[Category]:
        """Get the category mapped to an app."""
        query = """
            SELECT c.*
            FROM categories c
            JOIN app_category_mappings m ON c.id = m.category_id
            WHERE m.app_name = ?
        """
        row = self._db.fetch_one(query, (app_name,))
        return self._row_to_model(row) if row else None


class AppCategoryMappingRepository(BaseRepository[AppCategoryMapping]):
    """Repository for managing app-to-category mappings."""

    def __init__(self, db_manager: Optional[DatabaseManager] = None) -> None:
        super().__init__(db_manager)

    @property
    def table_name(self) -> str:
        return "app_category_mappings"

    def _row_to_model(self, row: Any) -> AppCategoryMapping:
        """Convert database row to AppCategoryMapping model."""
        return AppCategoryMapping(
            id=row["id"],
            app_name=row["app_name"],
            category_id=row["category_id"],
        )

    def _model_to_row(self, model: AppCategoryMapping) -> dict[str, Any]:
        """Convert AppCategoryMapping model to database row dict."""
        return {
            "app_name": model.app_name,
            "category_id": model.category_id,
        }

    def create(self, mapping: AppCategoryMapping) -> AppCategoryMapping:
        """Create a new app-category mapping."""
        query = """
            INSERT OR REPLACE INTO app_category_mappings (app_name, category_id)
            VALUES (?, ?)
        """
        cursor = self._db.execute(query, (mapping.app_name, mapping.category_id))
        mapping.id = cursor.lastrowid
        logger.debug(f"Created mapping: {mapping.app_name} -> category {mapping.category_id}")
        return mapping

    def get_by_app_name(self, app_name: str) -> Optional[AppCategoryMapping]:
        """Get mapping by app name."""
        query = "SELECT * FROM app_category_mappings WHERE app_name = ?"
        row = self._db.fetch_one(query, (app_name,))
        return self._row_to_model(row) if row else None

    def get_by_category(self, category_id: int) -> list[AppCategoryMapping]:
        """Get all mappings for a category."""
        query = "SELECT * FROM app_category_mappings WHERE category_id = ?"
        rows = self._db.fetch_all(query, (category_id,))
        return [self._row_to_model(row) for row in rows]

    def delete_by_app_name(self, app_name: str) -> bool:
        """Delete mapping by app name."""
        query = "DELETE FROM app_category_mappings WHERE app_name = ?"
        cursor = self._db.execute(query, (app_name,))
        return cursor.rowcount > 0

    def bulk_create(self, mappings: list[AppCategoryMapping]) -> int:
        """Bulk create app-category mappings."""
        if not mappings:
            return 0

        query = """
            INSERT OR REPLACE INTO app_category_mappings (app_name, category_id)
            VALUES (?, ?)
        """
        params_list = [(m.app_name, m.category_id) for m in mappings]
        cursor = self._db.executemany(query, params_list)
        return cursor.rowcount

    def get_all_with_categories(self) -> list[dict[str, Any]]:
        """Get all mappings with category names."""
        query = """
            SELECT m.id, m.app_name, m.category_id, c.name as category_name, c.color
            FROM app_category_mappings m
            JOIN categories c ON m.category_id = c.id
            ORDER BY c.sort_order, m.app_name
        """
        rows = self._db.fetch_all(query)
        return [
            {
                "id": row["id"],
                "app_name": row["app_name"],
                "category_id": row["category_id"],
                "category_name": row["category_name"],
                "color": row["color"],
            }
            for row in rows
        ]
