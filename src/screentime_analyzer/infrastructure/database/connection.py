"""Database connection management."""

from __future__ import annotations

import logging
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Generator, Optional

from screentime_analyzer.infrastructure.database.schema import (
    CREATE_INDEXES,
    CREATE_TABLES,
    DEFAULT_APP_MAPPINGS,
    DEFAULT_CATEGORIES,
    DEFAULT_SETTINGS,
    SCHEMA_VERSION,
    SEED_APP_MAPPINGS,
    SEED_CATEGORIES,
    SEED_SETTINGS,
)
from screentime_analyzer.utils.exceptions import (
    DatabaseConnectionError,
    DatabaseMigrationError,
)

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Manages SQLite database connections and initialization."""

    _instance: Optional[DatabaseManager] = None
    _lock = threading.Lock()

    def __new__(cls, db_path: Optional[Path] = None) -> DatabaseManager:
        """Singleton pattern for database manager."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self, db_path: Optional[Path] = None) -> None:
        """Initialize database manager."""
        if self._initialized:
            return

        self._db_path = db_path or self._get_default_db_path()
        self._connection: Optional[sqlite3.Connection] = None
        self._local = threading.local()
        self._initialized = True

        logger.info(f"Database manager initialized with path: {self._db_path}")

    @staticmethod
    def _get_default_db_path() -> Path:
        """Get default database path in user data directory."""
        import platform

        system = platform.system()
        if system == "Darwin":
            base = Path.home() / "Library" / "Application Support"
        elif system == "Windows":
            base = Path(Path.home(), "AppData", "Local")
        else:
            base = Path.home() / ".local" / "share"

        app_dir = base / "ScreenTimeAnalyzer"
        app_dir.mkdir(parents=True, exist_ok=True)
        return app_dir / "screentime.db"

    @property
    def db_path(self) -> Path:
        """Return database path."""
        return self._db_path

    def get_connection(self) -> sqlite3.Connection:
        """Get or create a thread-local database connection."""
        if not hasattr(self._local, "connection") or self._local.connection is None:
            try:
                self._local.connection = sqlite3.connect(
                    str(self._db_path),
                    detect_types=sqlite3.PARSE_DECLTYPES | sqlite3.PARSE_COLNAMES,
                    check_same_thread=False,
                )
                self._local.connection.row_factory = sqlite3.Row
                # Enable foreign keys
                self._local.connection.execute("PRAGMA foreign_keys = ON")
                logger.debug(f"Created new database connection for thread {threading.current_thread().name}")
            except sqlite3.Error as e:
                raise DatabaseConnectionError(f"Failed to connect to database: {e}")

        return self._local.connection

    @contextmanager
    def transaction(self) -> Generator[sqlite3.Connection, None, None]:
        """Context manager for database transactions."""
        conn = self.get_connection()
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"Transaction rolled back: {e}")
            raise

    def execute(self, query: str, params: tuple[Any, ...] = ()) -> sqlite3.Cursor:
        """Execute a query and return cursor."""
        conn = self.get_connection()
        try:
            cursor = conn.execute(query, params)
            conn.commit()
            return cursor
        except sqlite3.Error as e:
            logger.error(f"Query execution failed: {e}\nQuery: {query}")
            raise

    def executemany(self, query: str, params_list: list[tuple[Any, ...]]) -> sqlite3.Cursor:
        """Execute a query with multiple parameter sets."""
        conn = self.get_connection()
        try:
            cursor = conn.executemany(query, params_list)
            conn.commit()
            return cursor
        except sqlite3.Error as e:
            logger.error(f"Batch execution failed: {e}")
            raise

    def fetch_one(self, query: str, params: tuple[Any, ...] = ()) -> Optional[sqlite3.Row]:
        """Execute query and fetch one result."""
        cursor = self.execute(query, params)
        return cursor.fetchone()

    def fetch_all(self, query: str, params: tuple[Any, ...] = ()) -> list[sqlite3.Row]:
        """Execute query and fetch all results."""
        cursor = self.execute(query, params)
        return cursor.fetchall()

    def initialize_database(self) -> None:
        """Initialize database schema and seed data."""
        logger.info("Initializing database...")

        try:
            conn = self.get_connection()

            # Check current schema version
            current_version = self._get_schema_version()

            if current_version == 0:
                # Fresh install - create all tables
                logger.info("Creating database schema...")
                conn.executescript(CREATE_TABLES)
                conn.executescript(CREATE_INDEXES)

                # Seed default data
                self._seed_default_data()

                # Update schema version
                self._set_schema_version(SCHEMA_VERSION)
                logger.info(f"Database schema created (version {SCHEMA_VERSION})")

            elif current_version < SCHEMA_VERSION:
                # Run migrations
                self._run_migrations(current_version, SCHEMA_VERSION)

            else:
                logger.info(f"Database schema is up to date (version {current_version})")

            conn.commit()

        except sqlite3.Error as e:
            raise DatabaseMigrationError(f"Database initialization failed: {e}")

    def _get_schema_version(self) -> int:
        """Get current schema version."""
        try:
            result = self.fetch_one("SELECT version FROM schema_version ORDER BY version DESC LIMIT 1")
            return result["version"] if result else 0
        except sqlite3.OperationalError:
            # Table doesn't exist yet
            return 0

    def _set_schema_version(self, version: int) -> None:
        """Set schema version."""
        self.execute("INSERT OR REPLACE INTO schema_version (version) VALUES (?)", (version,))

    def _seed_default_data(self) -> None:
        """Seed default categories and settings."""
        logger.info("Seeding default data...")
        conn = self.get_connection()

        # Seed categories
        conn.executemany(SEED_CATEGORIES, DEFAULT_CATEGORIES)

        # Seed settings
        conn.executemany(SEED_SETTINGS, DEFAULT_SETTINGS)

        # Seed app mappings
        conn.executemany(SEED_APP_MAPPINGS, DEFAULT_APP_MAPPINGS)

        logger.info("Default data seeded successfully")

    def _run_migrations(self, from_version: int, to_version: int) -> None:
        """Run database migrations."""
        logger.info(f"Running migrations from v{from_version} to v{to_version}")

        migrations = {
            # Add migrations as needed:
            # 2: self._migrate_v1_to_v2,
        }

        for version in range(from_version + 1, to_version + 1):
            if version in migrations:
                logger.info(f"Running migration to v{version}...")
                migrations[version]()
                self._set_schema_version(version)

    def close(self) -> None:
        """Close database connection."""
        if hasattr(self._local, "connection") and self._local.connection:
            self._local.connection.close()
            self._local.connection = None
            logger.debug("Database connection closed")

    def close_all(self) -> None:
        """Close all connections (for cleanup)."""
        self.close()
        DatabaseManager._instance = None

    @classmethod
    def reset_instance(cls) -> None:
        """Reset singleton instance (mainly for testing)."""
        with cls._lock:
            if cls._instance and hasattr(cls._instance, "_local"):
                cls._instance.close()
            cls._instance = None
