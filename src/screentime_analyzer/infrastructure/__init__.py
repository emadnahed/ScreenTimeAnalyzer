"""Infrastructure layer for database, importers, and external services."""

# Note: Imports are lazy to avoid circular dependencies.
# Import directly from submodules:
#   from screentime_analyzer.infrastructure.database import DatabaseManager
#   from screentime_analyzer.infrastructure.importers import CSVImporter
#   from screentime_analyzer.infrastructure.notifications import NotificationService

__all__ = [
    "database",
    "importers",
    "notifications",
    "reports",
]
