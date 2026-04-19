"""Pytest configuration and fixtures."""

from __future__ import annotations

import os
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from typing import Generator

import pytest

from screentime_analyzer.core.models import AppUsage, Category, Goal, GoalPeriod, GoalType
from screentime_analyzer.infrastructure.database import DatabaseManager


@pytest.fixture(scope="function")
def temp_db_path() -> Generator[Path, None, None]:
    """Create a temporary database path."""
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    yield Path(path)
    # Cleanup
    if os.path.exists(path):
        os.unlink(path)


@pytest.fixture(scope="function")
def db_manager(temp_db_path: Path) -> Generator[DatabaseManager, None, None]:
    """Create a database manager with temporary database."""
    DatabaseManager.reset_instance()
    manager = DatabaseManager(temp_db_path)
    manager.initialize_database()
    yield manager
    manager.close()
    DatabaseManager.reset_instance()


@pytest.fixture
def sample_category() -> Category:
    """Create a sample category."""
    return Category(
        name="Test Category",
        color="#6366f1",
        icon="test",
        is_default=False,
    )


@pytest.fixture
def sample_app_usage() -> AppUsage:
    """Create a sample app usage record."""
    return AppUsage(
        app_name="TestApp",
        usage_date=datetime.now(),
        usage_minutes=60,
        notifications=10,
        times_opened=5,
    )


@pytest.fixture
def sample_goal() -> Goal:
    """Create a sample goal."""
    return Goal(
        name="Test Goal",
        goal_type=GoalType.TOTAL,
        period=GoalPeriod.DAILY,
        target_minutes=120,
        is_active=True,
    )


@pytest.fixture
def sample_usage_data(db_manager: DatabaseManager) -> list[AppUsage]:
    """Create sample usage data in the database."""
    from screentime_analyzer.core.repositories import UsageRepository

    repo = UsageRepository(db_manager)

    usages = []
    apps = ["Instagram", "YouTube", "Twitter", "WhatsApp", "Chrome"]
    base_date = datetime.now() - timedelta(days=7)

    for day in range(7):
        date = base_date + timedelta(days=day)
        for app in apps:
            usage = AppUsage(
                app_name=app,
                usage_date=date,
                usage_minutes=30 + (day * 5),  # Varying usage
                notifications=10 + day,
                times_opened=5,
            )
            repo.create(usage)
            usages.append(usage)

    return usages


@pytest.fixture
def sample_categories(db_manager: DatabaseManager) -> list[Category]:
    """Get the default categories from the database."""
    from screentime_analyzer.core.repositories import CategoryRepository

    repo = CategoryRepository(db_manager)
    return repo.get_all()


@pytest.fixture(autouse=True)
def reset_singletons() -> Generator[None, None, None]:
    """Reset singleton instances before each test."""
    yield

    # Reset singletons after test
    DatabaseManager.reset_instance()

    try:
        from screentime_analyzer.infrastructure.notifications.notification_service import NotificationService
        NotificationService.reset_instance()
    except (ImportError, ModuleNotFoundError):
        pass  # Notification dependencies not available, skip
