"""Unit tests for core models."""

import pytest
from datetime import datetime

from screentime_analyzer.core.models import (
    AppUsage,
    Category,
    Goal,
    GoalPeriod,
    GoalType,
    ImportSource,
)


class TestCategory:
    """Tests for Category model."""

    def test_create_category(self) -> None:
        """Test creating a category."""
        category = Category(name="Social", color="#ec4899", icon="users")
        assert category.name == "Social"
        assert category.color == "#ec4899"
        assert category.icon == "users"
        assert category.is_default is False

    def test_category_requires_name(self) -> None:
        """Test that category requires a name."""
        with pytest.raises(ValueError, match="name cannot be empty"):
            Category(name="")


class TestAppUsage:
    """Tests for AppUsage model."""

    def test_create_app_usage(self) -> None:
        """Test creating an app usage record."""
        usage = AppUsage(
            app_name="Instagram",
            usage_minutes=60,
            notifications=25,
            times_opened=10,
        )
        assert usage.app_name == "Instagram"
        assert usage.usage_minutes == 60
        assert usage.usage_hours == 1.0
        assert usage.notifications == 25
        assert usage.times_opened == 10

    def test_app_usage_requires_name(self) -> None:
        """Test that app usage requires a name."""
        with pytest.raises(ValueError, match="name cannot be empty"):
            AppUsage(app_name="", usage_minutes=60)

    def test_app_usage_rejects_negative_values(self) -> None:
        """Test that negative values are rejected."""
        with pytest.raises(ValueError, match="cannot be negative"):
            AppUsage(app_name="Test", usage_minutes=-10)

        with pytest.raises(ValueError, match="cannot be negative"):
            AppUsage(app_name="Test", usage_minutes=10, notifications=-5)

    def test_usage_hours_property(self) -> None:
        """Test usage_hours calculation."""
        usage = AppUsage(app_name="Test", usage_minutes=90)
        assert usage.usage_hours == 1.5


class TestGoal:
    """Tests for Goal model."""

    def test_create_app_goal(self) -> None:
        """Test creating an app-type goal."""
        goal = Goal(
            name="Instagram Limit",
            goal_type=GoalType.APP,
            period=GoalPeriod.DAILY,
            target_minutes=60,
            app_name="Instagram",
        )
        assert goal.name == "Instagram Limit"
        assert goal.goal_type == GoalType.APP
        assert goal.target_minutes == 60
        assert goal.app_name == "Instagram"

    def test_goal_requires_name(self) -> None:
        """Test that goal requires a name."""
        with pytest.raises(ValueError, match="name cannot be empty"):
            Goal(
                name="",
                goal_type=GoalType.TOTAL,
                target_minutes=120,
            )

    def test_goal_requires_positive_target(self) -> None:
        """Test that goal requires positive target."""
        with pytest.raises(ValueError, match="must be positive"):
            Goal(
                name="Test",
                goal_type=GoalType.TOTAL,
                target_minutes=0,
            )

    def test_app_goal_requires_app_name(self) -> None:
        """Test that app-type goal requires app_name."""
        with pytest.raises(ValueError, match="App name is required"):
            Goal(
                name="Test",
                goal_type=GoalType.APP,
                target_minutes=60,
            )

    def test_category_goal_requires_category_id(self) -> None:
        """Test that category-type goal requires category_id."""
        with pytest.raises(ValueError, match="Category ID is required"):
            Goal(
                name="Test",
                goal_type=GoalType.CATEGORY,
                target_minutes=60,
            )

    def test_progress_percentage(self) -> None:
        """Test progress percentage calculation."""
        goal = Goal(
            name="Test",
            goal_type=GoalType.TOTAL,
            target_minutes=100,
        )
        goal.current_progress = 50
        assert goal.progress_percentage == 50.0

        goal.current_progress = 120
        assert goal.progress_percentage == 120.0

    def test_is_exceeded(self) -> None:
        """Test is_exceeded property."""
        goal = Goal(
            name="Test",
            goal_type=GoalType.TOTAL,
            target_minutes=100,
        )
        goal.current_progress = 50
        assert goal.is_exceeded is False

        goal.current_progress = 100
        assert goal.is_exceeded is False

        goal.current_progress = 101
        assert goal.is_exceeded is True

    def test_is_warning(self) -> None:
        """Test is_warning property."""
        goal = Goal(
            name="Test",
            goal_type=GoalType.TOTAL,
            target_minutes=100,
        )
        goal.current_progress = 79
        assert goal.is_warning is False

        goal.current_progress = 80
        assert goal.is_warning is True

        goal.current_progress = 100
        assert goal.is_warning is True
