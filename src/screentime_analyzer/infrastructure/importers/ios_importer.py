"""iOS Screen Time data importer."""

from __future__ import annotations

import json
import logging
import plistlib
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Optional

from screentime_analyzer.core.models import AppUsage
from screentime_analyzer.core.repositories import UsageRepository
from screentime_analyzer.infrastructure.database import DatabaseManager

logger = logging.getLogger(__name__)


@dataclass
class IOSImportResult:
    """Result of an iOS import operation."""

    records_imported: int = 0
    records_skipped: int = 0
    errors: list[str] = None

    def __post_init__(self) -> None:
        if self.errors is None:
            self.errors = []


class IOSImporter:
    """Importer for iOS Screen Time data.

    iOS Screen Time data can be exported in various formats:
    - JSON from third-party apps
    - Plist from direct backup extraction
    - CSV exports from apps like "Screen Time - App Usage"
    """

    # Known iOS app categories
    IOS_CATEGORIES = {
        "Social Networking": "Social",
        "Entertainment": "Entertainment",
        "Productivity": "Productivity",
        "Games": "Games",
        "Education": "Education",
        "Health & Fitness": "Health",
        "Utilities": "Utilities",
        "Photo & Video": "Media",
        "News": "Information",
        "Shopping": "Shopping",
        "Finance": "Finance",
        "Travel": "Travel",
        "Music": "Entertainment",
        "Books": "Reading",
        "Reference": "Information",
        "Weather": "Utilities",
        "Food & Drink": "Lifestyle",
        "Lifestyle": "Lifestyle",
    }

    def __init__(self, db_manager: Optional[DatabaseManager] = None) -> None:
        """Initialize iOS importer."""
        self._db = db_manager or DatabaseManager()
        self._usage_repo = UsageRepository(self._db)

    def import_file(self, file_path: str) -> IOSImportResult:
        """Import data from a file.

        Args:
            file_path: Path to the iOS data file

        Returns:
            Import result with counts and errors
        """
        path = Path(file_path)

        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        suffix = path.suffix.lower()

        if suffix == ".json":
            return self._import_json(path)
        elif suffix == ".plist":
            return self._import_plist(path)
        elif suffix == ".csv":
            # Delegate to CSV importer for CSV files
            from screentime_analyzer.infrastructure.importers.csv_importer import CSVImporter
            csv_importer = CSVImporter(self._db)
            result = csv_importer.import_file(str(path))
            return IOSImportResult(
                records_imported=result.records_imported,
                records_skipped=result.records_skipped,
                errors=result.errors,
            )
        else:
            raise ValueError(f"Unsupported file format: {suffix}")

    def _import_json(self, path: Path) -> IOSImportResult:
        """Import from JSON file."""
        result = IOSImportResult()

        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)

            # Handle different JSON structures
            if isinstance(data, list):
                # List of usage records
                for record in data:
                    try:
                        usage = self._parse_json_record(record)
                        if usage:
                            self._usage_repo.upsert(usage)
                            result.records_imported += 1
                    except Exception as e:
                        result.records_skipped += 1
                        result.errors.append(str(e))

            elif isinstance(data, dict):
                # Nested structure (by date or app)
                if "usage" in data:
                    records = data["usage"]
                elif "data" in data:
                    records = data["data"]
                elif "screenTime" in data:
                    records = data["screenTime"]
                else:
                    records = [data]

                for record in records:
                    try:
                        usage = self._parse_json_record(record)
                        if usage:
                            self._usage_repo.upsert(usage)
                            result.records_imported += 1
                    except Exception as e:
                        result.records_skipped += 1
                        result.errors.append(str(e))

            logger.info(f"iOS JSON import: {result.records_imported} imported, {result.records_skipped} skipped")

        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON file: {e}")

        return result

    def _import_plist(self, path: Path) -> IOSImportResult:
        """Import from plist file (iOS backup format)."""
        result = IOSImportResult()

        try:
            with open(path, "rb") as f:
                data = plistlib.load(f)

            # Parse screen time plist structure
            usage_data = data.get("ScreenTimeUsage", data.get("usage", data))

            if isinstance(usage_data, dict):
                for date_key, apps in usage_data.items():
                    try:
                        usage_date = self._parse_date(date_key)
                        if isinstance(apps, dict):
                            for app_name, app_data in apps.items():
                                try:
                                    usage = self._parse_plist_app_data(
                                        app_name, app_data, usage_date
                                    )
                                    if usage:
                                        self._usage_repo.upsert(usage)
                                        result.records_imported += 1
                                except Exception as e:
                                    result.records_skipped += 1
                                    result.errors.append(f"{app_name}: {e}")
                    except Exception as e:
                        result.errors.append(f"Date {date_key}: {e}")

            logger.info(f"iOS plist import: {result.records_imported} imported, {result.records_skipped} skipped")

        except Exception as e:
            raise ValueError(f"Invalid plist file: {e}")

        return result

    def _parse_json_record(self, record: dict) -> Optional[AppUsage]:
        """Parse a JSON record into an AppUsage object."""
        # Handle various JSON field names
        app_name = (
            record.get("app")
            or record.get("appName")
            or record.get("application")
            or record.get("name")
        )

        if not app_name:
            return None

        # Parse date
        date_str = (
            record.get("date")
            or record.get("day")
            or record.get("timestamp")
        )
        usage_date = self._parse_date(date_str) if date_str else datetime.now().date()

        # Parse usage minutes
        usage_minutes = (
            record.get("usageMinutes")
            or record.get("usage")
            or record.get("minutes")
            or record.get("duration", 0) / 60  # Convert seconds to minutes
            or 0
        )

        # Parse other fields
        notifications = (
            record.get("notifications")
            or record.get("notificationCount")
            or 0
        )

        times_opened = (
            record.get("timesOpened")
            or record.get("opens")
            or record.get("pickups")
            or record.get("launches")
            or 0
        )

        category = record.get("category") or record.get("categoryName")

        return AppUsage(
            app_name=app_name,
            usage_date=datetime.combine(usage_date, datetime.min.time()),
            usage_minutes=int(usage_minutes),
            notifications=int(notifications),
            times_opened=int(times_opened),
            category_name=self._map_category(category) if category else None,
        )

    def _parse_plist_app_data(
        self, app_name: str, app_data: Any, usage_date: datetime
    ) -> Optional[AppUsage]:
        """Parse plist app data into AppUsage object."""
        if isinstance(app_data, (int, float)):
            # Simple minutes value
            usage_minutes = int(app_data)
            notifications = 0
            times_opened = 0
        elif isinstance(app_data, dict):
            usage_minutes = int(
                app_data.get("totalMinutes", 0)
                or app_data.get("usage", 0)
                or app_data.get("duration", 0) / 60
            )
            notifications = int(app_data.get("notifications", 0))
            times_opened = int(app_data.get("pickups", 0) or app_data.get("opens", 0))
        else:
            return None

        return AppUsage(
            app_name=app_name,
            usage_date=usage_date,
            usage_minutes=usage_minutes,
            notifications=notifications,
            times_opened=times_opened,
        )

    def _parse_date(self, date_str: str) -> datetime:
        """Parse a date string in various formats."""
        if isinstance(date_str, datetime):
            return date_str

        formats = [
            "%Y-%m-%d",
            "%Y/%m/%d",
            "%m/%d/%Y",
            "%d/%m/%Y",
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%dT%H:%M:%SZ",
            "%Y%m%d",
        ]

        for fmt in formats:
            try:
                return datetime.strptime(date_str, fmt)
            except ValueError:
                continue

        raise ValueError(f"Cannot parse date: {date_str}")

    def _map_category(self, ios_category: str) -> str:
        """Map iOS category to our internal category."""
        return self.IOS_CATEGORIES.get(ios_category, ios_category)
