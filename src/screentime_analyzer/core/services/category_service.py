"""Category service for managing app categories."""

from __future__ import annotations

import logging
from typing import Optional

from screentime_analyzer.core.models import AppCategoryMapping, Category
from screentime_analyzer.core.repositories import (
    AppCategoryMappingRepository,
    CategoryRepository,
)
from screentime_analyzer.infrastructure.database import DatabaseManager
from screentime_analyzer.utils.exceptions import DuplicateRecordError, RecordNotFoundError

logger = logging.getLogger(__name__)


class CategoryService:
    """Service for managing app categories and mappings."""

    def __init__(
        self,
        db_manager: Optional[DatabaseManager] = None,
        category_repo: Optional[CategoryRepository] = None,
        mapping_repo: Optional[AppCategoryMappingRepository] = None,
    ) -> None:
        """Initialize category service."""
        self._db = db_manager or DatabaseManager()
        self._category_repo = category_repo or CategoryRepository(self._db)
        self._mapping_repo = mapping_repo or AppCategoryMappingRepository(self._db)

    def get_all_categories(self) -> list[Category]:
        """Get all categories ordered by sort_order."""
        return self._category_repo.get_all()

    def get_category(self, category_id: int) -> Optional[Category]:
        """Get a category by ID."""
        return self._category_repo.get_by_id(category_id)

    def get_category_by_name(self, name: str) -> Optional[Category]:
        """Get a category by name."""
        return self._category_repo.get_by_name(name)

    def create_category(
        self,
        name: str,
        color: str = "#6366f1",
        icon: str = "folder",
    ) -> Category:
        """Create a new category."""
        # Validate inputs
        if not name or not name.strip():
            raise ValueError("Category name cannot be empty")

        # Check for duplicate
        existing = self._category_repo.get_by_name(name.strip())
        if existing:
            raise DuplicateRecordError("Category", "name", name)

        # Get next sort order
        categories = self._category_repo.get_all()
        max_order = max((c.sort_order for c in categories), default=0)

        category = Category(
            name=name.strip(),
            color=color,
            icon=icon,
            is_default=False,
            sort_order=max_order + 1,
        )

        return self._category_repo.create(category)

    def update_category(
        self,
        category_id: int,
        name: Optional[str] = None,
        color: Optional[str] = None,
        icon: Optional[str] = None,
    ) -> Category:
        """Update an existing category."""
        category = self._category_repo.get_by_id(category_id)
        if not category:
            raise RecordNotFoundError("Category", category_id)

        if name is not None:
            if not name.strip():
                raise ValueError("Category name cannot be empty")
            # Check for duplicate name (excluding current category)
            existing = self._category_repo.get_by_name(name.strip())
            if existing and existing.id != category_id:
                raise DuplicateRecordError("Category", "name", name)
            category.name = name.strip()

        if color is not None:
            category.color = color

        if icon is not None:
            category.icon = icon

        return self._category_repo.update(category)

    def delete_category(self, category_id: int) -> bool:
        """Delete a category.

        Note: Cannot delete default categories.
        """
        category = self._category_repo.get_by_id(category_id)
        if not category:
            raise RecordNotFoundError("Category", category_id)

        if category.is_default:
            raise ValueError("Cannot delete default categories")

        # Get "Other" category for reassignment
        other_category = self._category_repo.get_by_name("Other")
        if other_category:
            # Reassign apps from deleted category to "Other"
            mappings = self._mapping_repo.get_by_category(category_id)
            for mapping in mappings:
                mapping.category_id = other_category.id
                self._mapping_repo.create(mapping)

        return self._category_repo.delete(category_id)

    def reorder_categories(self, category_ids: list[int]) -> None:
        """Reorder categories by setting sort_order based on list position."""
        for order, cat_id in enumerate(category_ids):
            category = self._category_repo.get_by_id(cat_id)
            if category:
                category.sort_order = order
                self._category_repo.update(category)

    def get_category_for_app(self, app_name: str) -> Optional[Category]:
        """Get the category assigned to an app."""
        return self._category_repo.get_category_for_app(app_name)

    def assign_app_to_category(self, app_name: str, category_id: int) -> AppCategoryMapping:
        """Assign an app to a category."""
        # Verify category exists
        category = self._category_repo.get_by_id(category_id)
        if not category:
            raise RecordNotFoundError("Category", category_id)

        mapping = AppCategoryMapping(
            app_name=app_name,
            category_id=category_id,
        )

        return self._mapping_repo.create(mapping)

    def remove_app_category(self, app_name: str) -> bool:
        """Remove the category assignment for an app."""
        return self._mapping_repo.delete_by_app_name(app_name)

    def get_all_app_mappings(self) -> list[dict]:
        """Get all app-to-category mappings with category details."""
        return self._mapping_repo.get_all_with_categories()

    def get_apps_in_category(self, category_id: int) -> list[str]:
        """Get all apps assigned to a category."""
        mappings = self._mapping_repo.get_by_category(category_id)
        return [m.app_name for m in mappings]

    def auto_categorize_app(self, app_name: str) -> Optional[Category]:
        """Attempt to automatically categorize an app based on its name.

        Returns the category if auto-categorized, None otherwise.
        """
        # Check if already mapped
        existing = self._category_repo.get_category_for_app(app_name)
        if existing:
            return existing

        # Simple keyword-based categorization
        app_lower = app_name.lower()

        category_keywords = {
            "Social": ["instagram", "facebook", "twitter", "tiktok", "snapchat", "linkedin", "reddit"],
            "Communication": ["whatsapp", "telegram", "messenger", "discord", "slack", "zoom", "teams", "message"],
            "Entertainment": ["youtube", "netflix", "spotify", "twitch", "disney", "prime video", "hulu"],
            "Games": ["game", "play", "candy", "clash", "pubg", "fortnite", "minecraft", "roblox"],
            "Productivity": ["docs", "word", "excel", "notion", "evernote", "calendar", "notes", "drive"],
            "News & Reading": ["news", "kindle", "medium", "pocket", "reader", "book"],
            "Health & Fitness": ["health", "fitness", "strava", "workout", "run", "gym"],
            "Education": ["duolingo", "coursera", "khan", "learn", "study", "udemy"],
            "Shopping": ["amazon", "ebay", "shop", "store", "buy", "cart"],
        }

        for category_name, keywords in category_keywords.items():
            for keyword in keywords:
                if keyword in app_lower:
                    category = self._category_repo.get_by_name(category_name)
                    if category:
                        self.assign_app_to_category(app_name, category.id)
                        logger.info(f"Auto-categorized '{app_name}' as '{category_name}'")
                        return category

        return None

    def bulk_categorize_apps(self, app_names: list[str]) -> dict[str, Optional[str]]:
        """Auto-categorize multiple apps.

        Returns a dict mapping app names to their assigned category names (or None).
        """
        results: dict[str, Optional[str]] = {}

        for app_name in app_names:
            category = self.auto_categorize_app(app_name)
            results[app_name] = category.name if category else None

        categorized = sum(1 for v in results.values() if v is not None)
        logger.info(f"Auto-categorized {categorized}/{len(app_names)} apps")

        return results

    def get_uncategorized_apps(self) -> list[str]:
        """Get list of apps without a category assignment.

        Note: This requires usage data to be imported first.
        """
        from screentime_analyzer.core.repositories import UsageRepository

        usage_repo = UsageRepository(self._db)
        all_apps = usage_repo.get_unique_apps()
        all_mappings = {m["app_name"] for m in self._mapping_repo.get_all_with_categories()}

        return [app for app in all_apps if app not in all_mappings]
