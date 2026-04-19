"""Database infrastructure."""

from screentime_analyzer.infrastructure.database.connection import DatabaseManager
from screentime_analyzer.infrastructure.database.schema import (
    CREATE_INDEXES,
    CREATE_TABLES,
    DEFAULT_CATEGORIES,
    QUERIES,
    SCHEMA_VERSION,
)

__all__ = [
    "CREATE_INDEXES",
    "CREATE_TABLES",
    "DEFAULT_CATEGORIES",
    "DatabaseManager",
    "QUERIES",
    "SCHEMA_VERSION",
]
