"""CSV importer for screen time data."""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import pandas as pd

from screentime_analyzer.core.models import AppUsage, ImportHistory, ImportSource, ImportStatus
from screentime_analyzer.core.repositories import ImportHistoryRepository, UsageRepository
from screentime_analyzer.core.services.category_service import CategoryService
from screentime_analyzer.infrastructure.database import DatabaseManager
from screentime_analyzer.utils.exceptions import (
    DataValidationError,
    InvalidFileFormatError,
    MissingColumnsError,
)

logger = logging.getLogger(__name__)


class CSVImporter:
    """Importer for CSV screen time data files."""

    # Column name mappings for various formats
    COLUMN_MAPPINGS = {
        # Standard format (our format)
        "Date": "date",
        "App": "app_name",
        "Usage": "usage_minutes",
        "Notifications": "notifications",
        "Times opened": "times_opened",
        # Alternative names
        "date": "date",
        "app": "app_name",
        "app_name": "app_name",
        "usage": "usage_minutes",
        "usage_minutes": "usage_minutes",
        "minutes": "usage_minutes",
        "time": "usage_minutes",
        "notifications": "notifications",
        "notifs": "notifications",
        "times_opened": "times_opened",
        "opens": "times_opened",
        "opened": "times_opened",
        "times opened": "times_opened",
    }

    REQUIRED_COLUMNS = {"date", "app_name", "usage_minutes"}
    OPTIONAL_COLUMNS = {"notifications", "times_opened"}

    def __init__(
        self,
        db_manager: Optional[DatabaseManager] = None,
        usage_repo: Optional[UsageRepository] = None,
        history_repo: Optional[ImportHistoryRepository] = None,
        category_service: Optional[CategoryService] = None,
    ) -> None:
        """Initialize CSV importer."""
        self._db = db_manager or DatabaseManager()
        self._usage_repo = usage_repo or UsageRepository(self._db)
        self._history_repo = history_repo or ImportHistoryRepository(self._db)
        self._category_service = category_service or CategoryService(self._db)

    def import_file(
        self,
        file_path: str | Path,
        auto_categorize: bool = True,
        date_format: Optional[str] = None,
    ) -> ImportHistory:
        """Import a CSV file into the database.

        Args:
            file_path: Path to the CSV file
            auto_categorize: Whether to auto-categorize apps
            date_format: Optional date format string (e.g., '%m/%d/%Y')

        Returns:
            ImportHistory record with import results
        """
        file_path = Path(file_path)

        # Validate file exists
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        # Validate file extension
        if file_path.suffix.lower() != ".csv":
            raise InvalidFileFormatError(str(file_path), "csv", file_path.suffix)

        logger.info(f"Importing CSV file: {file_path}")

        try:
            # Read CSV
            df = pd.read_csv(file_path)

            # Normalize column names
            df = self._normalize_columns(df)

            # Validate required columns
            self._validate_columns(df, str(file_path))

            # Parse and validate data
            usages, errors = self._parse_data(df, date_format)

            # Auto-categorize apps
            if auto_categorize:
                app_names = list(set(u.app_name for u in usages))
                self._category_service.bulk_categorize_apps(app_names)

                # Update usages with category IDs
                for usage in usages:
                    category = self._category_service.get_category_for_app(usage.app_name)
                    if category:
                        usage.category_id = category.id

            # Save to database
            records_imported = self._usage_repo.bulk_upsert(usages)

            # Create import history
            status = ImportStatus.SUCCESS if not errors else ImportStatus.PARTIAL
            history = ImportHistory(
                source_type=ImportSource.CSV,
                file_path=str(file_path),
                records_imported=records_imported,
                records_skipped=len(errors),
                status=status,
                error_message="; ".join(errors[:5]) if errors else None,  # First 5 errors
            )
            self._history_repo.create(history)

            logger.info(
                f"Import complete: {records_imported} records imported, "
                f"{len(errors)} skipped"
            )

            return history

        except pd.errors.EmptyDataError:
            raise InvalidFileFormatError(str(file_path), "csv", "empty file")
        except pd.errors.ParserError as e:
            raise InvalidFileFormatError(str(file_path), "csv", str(e))

    def _normalize_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normalize column names to standard format."""
        # Create case-insensitive mapping
        column_map = {}
        for col in df.columns:
            col_lower = col.lower().strip()
            for original, standard in self.COLUMN_MAPPINGS.items():
                if col_lower == original.lower():
                    column_map[col] = standard
                    break

        return df.rename(columns=column_map)

    def _validate_columns(self, df: pd.DataFrame, file_path: str) -> None:
        """Validate that required columns are present."""
        missing = self.REQUIRED_COLUMNS - set(df.columns)
        if missing:
            raise MissingColumnsError(list(missing), file_path)

    def _parse_data(
        self, df: pd.DataFrame, date_format: Optional[str]
    ) -> tuple[list[AppUsage], list[str]]:
        """Parse DataFrame into AppUsage objects."""
        usages: list[AppUsage] = []
        errors: list[str] = []

        date_formats = [date_format] if date_format else [
            "%m/%d/%Y",
            "%Y-%m-%d",
            "%d/%m/%Y",
            "%Y/%m/%d",
            "%m-%d-%Y",
            "%d-%m-%Y",
        ]

        for idx, row in df.iterrows():
            row_num = idx + 2  # Account for header and 0-indexing

            try:
                # Parse date
                date_str = str(row["date"])
                usage_date = None

                for fmt in date_formats:
                    try:
                        usage_date = datetime.strptime(date_str, fmt)
                        break
                    except ValueError:
                        continue

                if usage_date is None:
                    errors.append(f"Row {row_num}: Invalid date format '{date_str}'")
                    continue

                # Parse app name
                app_name = str(row["app_name"]).strip()
                if not app_name or app_name.lower() == "nan":
                    errors.append(f"Row {row_num}: Empty app name")
                    continue

                # Parse usage minutes
                try:
                    usage_minutes = int(float(row["usage_minutes"]))
                    if usage_minutes < 0:
                        errors.append(f"Row {row_num}: Negative usage minutes")
                        continue
                except (ValueError, TypeError):
                    errors.append(f"Row {row_num}: Invalid usage minutes '{row['usage_minutes']}'")
                    continue

                # Parse optional fields
                notifications = 0
                times_opened = 0

                if "notifications" in df.columns:
                    try:
                        val = row["notifications"]
                        if pd.notna(val):
                            notifications = max(0, int(float(val)))
                    except (ValueError, TypeError):
                        pass  # Use default 0

                if "times_opened" in df.columns:
                    try:
                        val = row["times_opened"]
                        if pd.notna(val):
                            times_opened = max(0, int(float(val)))
                    except (ValueError, TypeError):
                        pass  # Use default 0

                usages.append(AppUsage(
                    app_name=app_name,
                    usage_date=usage_date,
                    usage_minutes=usage_minutes,
                    notifications=notifications,
                    times_opened=times_opened,
                    source=ImportSource.CSV,
                ))

            except Exception as e:
                errors.append(f"Row {row_num}: {str(e)}")

        return usages, errors

    def validate_file(self, file_path: str | Path) -> dict[str, Any]:
        """Validate a CSV file without importing.

        Returns validation results including:
        - valid: bool
        - row_count: int
        - column_mapping: dict
        - sample_data: list
        - errors: list
        """
        file_path = Path(file_path)

        result = {
            "valid": False,
            "row_count": 0,
            "columns_found": [],
            "columns_mapped": {},
            "missing_columns": [],
            "sample_data": [],
            "errors": [],
            "date_format_detected": None,
        }

        try:
            # Check file exists
            if not file_path.exists():
                result["errors"].append(f"File not found: {file_path}")
                return result

            # Read CSV
            df = pd.read_csv(file_path)
            result["row_count"] = len(df)
            result["columns_found"] = list(df.columns)

            # Check column mappings
            normalized = self._normalize_columns(df)
            result["columns_mapped"] = {
                orig: norm for orig, norm in zip(df.columns, normalized.columns)
                if orig != norm
            }

            # Check for missing required columns
            missing = self.REQUIRED_COLUMNS - set(normalized.columns)
            result["missing_columns"] = list(missing)

            if missing:
                result["errors"].append(f"Missing required columns: {', '.join(missing)}")
                return result

            # Detect date format
            if len(df) > 0:
                sample_date = str(normalized["date"].iloc[0])
                date_formats = [
                    ("%m/%d/%Y", "MM/DD/YYYY"),
                    ("%Y-%m-%d", "YYYY-MM-DD"),
                    ("%d/%m/%Y", "DD/MM/YYYY"),
                ]
                for fmt, label in date_formats:
                    try:
                        datetime.strptime(sample_date, fmt)
                        result["date_format_detected"] = label
                        break
                    except ValueError:
                        continue

            # Get sample data
            result["sample_data"] = normalized.head(5).to_dict("records")

            result["valid"] = True

        except Exception as e:
            result["errors"].append(str(e))

        return result

    def get_import_history(self, limit: int = 10) -> list[ImportHistory]:
        """Get recent import history."""
        return self._history_repo.get_recent(limit)

    def preview_import(
        self, file_path: str | Path, limit: int = 10
    ) -> list[dict[str, Any]]:
        """Preview data from a CSV file without importing.

        Returns a list of dictionaries representing the first N rows.
        """
        file_path = Path(file_path)

        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        df = pd.read_csv(file_path, nrows=limit)
        df = self._normalize_columns(df)

        return df.to_dict("records")
