"""Unit tests for core services."""

import pytest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import MagicMock, patch
import tempfile
import os

from screentime_analyzer.core.models import (
    AppUsage,
    Category,
    Goal,
    GoalPeriod,
    GoalType,
    ImportSource,
)
from screentime_analyzer.core.services import (
    AnalyticsService,
    CategoryService,
    GoalService,
)
from screentime_analyzer.infrastructure.database import DatabaseManager


@pytest.fixture
def temp_db() -> Path:
    """Create a temporary database for testing."""
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    yield Path(path)
    # Cleanup
    DatabaseManager.reset_instance()
    if os.path.exists(path):
        os.unlink(path)


@pytest.fixture
def db_manager(temp_db: Path) -> DatabaseManager:
    """Create a database manager with temp database."""
    DatabaseManager.reset_instance()
    manager = DatabaseManager(temp_db)
    manager.initialize_database()
    return manager


class TestCategoryService:
    """Tests for CategoryService."""

    def test_get_all_categories(self, db_manager: DatabaseManager) -> None:
        """Test getting all categories."""
        service = CategoryService(db_manager)
        categories = service.get_all_categories()

        # Should have default categories
        assert len(categories) > 0
        names = [c.name for c in categories]
        assert "Social" in names
        assert "Productivity" in names

    def test_create_category(self, db_manager: DatabaseManager) -> None:
        """Test creating a new category."""
        service = CategoryService(db_manager)

        category = service.create_category(
            name="Custom Category",
            color="#ff0000",
            icon="star",
        )

        assert category.id is not None
        assert category.name == "Custom Category"
        assert category.color == "#ff0000"

    def test_create_duplicate_category_fails(self, db_manager: DatabaseManager) -> None:
        """Test that creating duplicate category fails."""
        from screentime_analyzer.utils.exceptions import DuplicateRecordError

        service = CategoryService(db_manager)

        with pytest.raises(DuplicateRecordError):
            service.create_category(name="Social")  # Already exists

    def test_auto_categorize_app(self, db_manager: DatabaseManager) -> None:
        """Test auto-categorizing an app."""
        service = CategoryService(db_manager)

        category = service.auto_categorize_app("Instagram")
        assert category is not None
        assert category.name == "Social"

        category = service.auto_categorize_app("YouTube")
        assert category is not None
        assert category.name == "Entertainment"


class TestGoalService:
    """Tests for GoalService."""

    def test_create_goal(self, db_manager: DatabaseManager) -> None:
        """Test creating a goal."""
        service = GoalService(db_manager)

        goal = service.create_goal(
            name="Daily Limit",
            target_minutes=120,
            goal_type=GoalType.TOTAL,
            period=GoalPeriod.DAILY,
        )

        assert goal.id is not None
        assert goal.name == "Daily Limit"
        assert goal.target_minutes == 120
        assert goal.is_active is True

    def test_create_app_goal(self, db_manager: DatabaseManager) -> None:
        """Test creating an app-specific goal."""
        service = GoalService(db_manager)

        goal = service.create_goal(
            name="Instagram Limit",
            target_minutes=30,
            goal_type=GoalType.APP,
            app_name="Instagram",
        )

        assert goal.app_name == "Instagram"

    def test_deactivate_goal(self, db_manager: DatabaseManager) -> None:
        """Test deactivating a goal."""
        service = GoalService(db_manager)

        goal = service.create_goal(
            name="Test Goal",
            target_minutes=60,
            goal_type=GoalType.TOTAL,
        )

        result = service.deactivate_goal(goal.id)
        assert result is True

        updated = service.get_goal(goal.id)
        assert updated.is_active is False

    def test_suggest_goal_target(self, db_manager: DatabaseManager) -> None:
        """Test goal target suggestion."""
        service = GoalService(db_manager)

        # With no data, should return default
        suggested = service.suggest_goal_target()
        assert suggested == 60  # Default


class TestAnalyticsService:
    """Tests for AnalyticsService."""

    def test_get_empty_usage_summary(self, db_manager: DatabaseManager) -> None:
        """Test getting usage summary with no data."""
        service = AnalyticsService(db_manager)

        start = datetime.now() - timedelta(days=7)
        end = datetime.now()

        summary = service.get_usage_summary(start, end)

        assert summary.total_minutes == 0
        assert summary.unique_apps == 0

    def test_correlation_with_no_data(self, db_manager: DatabaseManager) -> None:
        """Test correlation calculation with no data."""
        service = AnalyticsService(db_manager)

        start = datetime.now() - timedelta(days=7)
        end = datetime.now()

        result = service.calculate_correlation(start, end)

        assert result.correlation == 0.0
        assert result.sample_size == 0
