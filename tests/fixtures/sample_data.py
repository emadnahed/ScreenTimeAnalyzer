"""Test fixtures and sample data."""

from datetime import datetime, timedelta
from typing import Any

from screentime_analyzer.core.models import AppUsage, Category, Goal, GoalPeriod, GoalType, ImportSource


def create_sample_categories() -> list[Category]:
    """Create sample categories for testing."""
    return [
        Category(id=1, name="Social", color="#ec4899", icon="users", is_default=True),
        Category(id=2, name="Productivity", color="#22c55e", icon="briefcase", is_default=True),
        Category(id=3, name="Entertainment", color="#f59e0b", icon="film", is_default=True),
    ]


def create_sample_usages(days: int = 7) -> list[AppUsage]:
    """Create sample usage data for testing."""
    apps = [
        ("Instagram", 1),
        ("Whatsapp", 1),
        ("YouTube", 3),
        ("Slack", 2),
        ("Twitter", 1),
    ]

    usages = []
    base_date = datetime.now() - timedelta(days=days)

    for day in range(days):
        date = base_date + timedelta(days=day)
        for app_name, category_id in apps:
            usages.append(
                AppUsage(
                    app_name=app_name,
                    category_id=category_id,
                    usage_date=date,
                    usage_minutes=30 + (day * 5) + len(app_name),
                    notifications=10 + day,
                    times_opened=5 + day,
                    source=ImportSource.CSV,
                )
            )

    return usages


def create_sample_goals() -> list[Goal]:
    """Create sample goals for testing."""
    return [
        Goal(
            id=1,
            name="Daily Total Limit",
            goal_type=GoalType.TOTAL,
            period=GoalPeriod.DAILY,
            target_minutes=180,
            is_active=True,
        ),
        Goal(
            id=2,
            name="Instagram Limit",
            goal_type=GoalType.APP,
            period=GoalPeriod.DAILY,
            target_minutes=30,
            app_name="Instagram",
            is_active=True,
        ),
        Goal(
            id=3,
            name="Social Media Limit",
            goal_type=GoalType.CATEGORY,
            period=GoalPeriod.DAILY,
            target_minutes=60,
            category_id=1,
            is_active=True,
        ),
    ]


def create_sample_csv_content() -> str:
    """Create sample CSV content for import testing."""
    return """Date,App,Usage,Notifications,Times opened
08/26/2022,Instagram,38,70,49
08/27/2022,Instagram,39,43,48
08/28/2022,Instagram,64,231,55
08/26/2022,Whatsapp,82,209,105
08/27/2022,Whatsapp,69,111,68
08/28/2022,Whatsapp,130,183,86
"""


SAMPLE_CSV_PATH = "/tmp/test_screentime.csv"
