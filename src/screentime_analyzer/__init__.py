"""Screen Time Analyzer - A professional desktop application for analyzing screen time data."""

__version__ = "2.0.0"
__author__ = "Emaad"

# Core models are safe to import at module level
from screentime_analyzer.core.models import (
    AppUsage,
    Category,
    Goal,
    GoalPeriod,
    GoalType,
    ImportSource,
)

__all__ = [
    "AppUsage",
    "Category",
    "Goal",
    "GoalPeriod",
    "GoalType",
    "ImportSource",
    "__version__",
]


def __getattr__(name: str):
    """Lazy import of services and infrastructure to avoid circular imports."""
    if name == "AnalyticsService":
        from screentime_analyzer.core.services.analytics_service import AnalyticsService
        return AnalyticsService
    elif name == "CategoryService":
        from screentime_analyzer.core.services.category_service import CategoryService
        return CategoryService
    elif name == "GoalService":
        from screentime_analyzer.core.services.goal_service import GoalService
        return GoalService
    elif name == "DatabaseManager":
        from screentime_analyzer.infrastructure.database.connection import DatabaseManager
        return DatabaseManager
    elif name == "CSVImporter":
        from screentime_analyzer.infrastructure.importers.csv_importer import CSVImporter
        return CSVImporter
    elif name == "IOSImporter":
        from screentime_analyzer.infrastructure.importers.ios_importer import IOSImporter
        return IOSImporter
    elif name == "AndroidImporter":
        from screentime_analyzer.infrastructure.importers.android_importer import AndroidImporter
        return AndroidImporter
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
