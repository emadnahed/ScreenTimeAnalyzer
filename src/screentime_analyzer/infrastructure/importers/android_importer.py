"""Android Digital Wellbeing data importer."""

from __future__ import annotations

import json
import logging
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Optional

from screentime_analyzer.core.models import AppUsage
from screentime_analyzer.core.repositories import UsageRepository
from screentime_analyzer.infrastructure.database import DatabaseManager

logger = logging.getLogger(__name__)


@dataclass
class AndroidImportResult:
    """Result of an Android import operation."""

    records_imported: int = 0
    records_skipped: int = 0
    errors: list[str] = None

    def __post_init__(self) -> None:
        if self.errors is None:
            self.errors = []


class AndroidImporter:
    """Importer for Android Digital Wellbeing data.

    Android usage data can be exported in various formats:
    - JSON from Google Takeout
    - XML from app usage stats
    - CSV from third-party apps
    """

    # Known Android app categories
    ANDROID_CATEGORIES = {
        "Social": "Social",
        "Communication": "Social",
        "Entertainment": "Entertainment",
        "Video Players & Editors": "Entertainment",
        "Music & Audio": "Entertainment",
        "Games": "Games",
        "Productivity": "Productivity",
        "Tools": "Utilities",
        "Education": "Education",
        "Health & Fitness": "Health",
        "Shopping": "Shopping",
        "Finance": "Finance",
        "Travel & Local": "Travel",
        "News & Magazines": "Information",
        "Books & Reference": "Reading",
        "Weather": "Utilities",
        "Food & Drink": "Lifestyle",
        "Lifestyle": "Lifestyle",
        "Photography": "Media",
        "Business": "Productivity",
    }

    def __init__(self, db_manager: Optional[DatabaseManager] = None) -> None:
        """Initialize Android importer."""
        self._db = db_manager or DatabaseManager()
        self._usage_repo = UsageRepository(self._db)

    def import_file(self, file_path: str) -> AndroidImportResult:
        """Import data from a file.

        Args:
            file_path: Path to the Android data file

        Returns:
            Import result with counts and errors
        """
        path = Path(file_path)

        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        suffix = path.suffix.lower()

        if suffix == ".json":
            return self._import_json(path)
        elif suffix == ".xml":
            return self._import_xml(path)
        elif suffix == ".csv":
            # Delegate to CSV importer
            from screentime_analyzer.infrastructure.importers.csv_importer import CSVImporter
            csv_importer = CSVImporter(self._db)
            result = csv_importer.import_file(str(path))
            return AndroidImportResult(
                records_imported=result.records_imported,
                records_skipped=result.records_skipped,
                errors=result.errors,
            )
        else:
            raise ValueError(f"Unsupported file format: {suffix}")

    def _import_json(self, path: Path) -> AndroidImportResult:
        """Import from Google Takeout JSON format."""
        result = AndroidImportResult()

        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)

            # Google Takeout format has different structures
            if "Android Device Configuration Service" in str(data):
                # This is a device configuration file, not usage data
                raise ValueError("This appears to be a device configuration file, not usage data")

            # Try different structures
            records = []

            if isinstance(data, list):
                records = data
            elif isinstance(data, dict):
                # Look for usage data in common keys
                for key in ["usageEvents", "appUsage", "usage", "data", "activities"]:
                    if key in data:
                        records = data[key]
                        break

                # Handle day-by-day structure
                if not records and any(self._is_date_key(k) for k in data.keys()):
                    for date_key, day_data in data.items():
                        if self._is_date_key(date_key) and isinstance(day_data, (list, dict)):
                            if isinstance(day_data, list):
                                for item in day_data:
                                    item["_date"] = date_key
                                    records.append(item)
                            elif isinstance(day_data, dict):
                                for app, usage in day_data.items():
                                    records.append({
                                        "_date": date_key,
                                        "app": app,
                                        "usage": usage,
                                    })

            for record in records:
                try:
                    usage = self._parse_json_record(record)
                    if usage:
                        self._usage_repo.upsert(usage)
                        result.records_imported += 1
                except Exception as e:
                    result.records_skipped += 1
                    result.errors.append(str(e))

            logger.info(f"Android JSON import: {result.records_imported} imported, {result.records_skipped} skipped")

        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON file: {e}")

        return result

    def _import_xml(self, path: Path) -> AndroidImportResult:
        """Import from Android usage stats XML format."""
        result = AndroidImportResult()

        try:
            tree = ET.parse(path)
            root = tree.getroot()

            # Handle different XML structures
            for usage_elem in root.iter():
                if usage_elem.tag in ("package", "app", "usage", "stats"):
                    try:
                        usage = self._parse_xml_element(usage_elem)
                        if usage:
                            self._usage_repo.upsert(usage)
                            result.records_imported += 1
                    except Exception as e:
                        result.records_skipped += 1
                        result.errors.append(str(e))

            logger.info(f"Android XML import: {result.records_imported} imported, {result.records_skipped} skipped")

        except ET.ParseError as e:
            raise ValueError(f"Invalid XML file: {e}")

        return result

    def _parse_json_record(self, record: dict) -> Optional[AppUsage]:
        """Parse a JSON record into an AppUsage object."""
        # Handle various JSON field names
        app_name = (
            record.get("app")
            or record.get("packageName")
            or record.get("appName")
            or record.get("name")
            or record.get("package")
        )

        if not app_name:
            return None

        # Clean up package name to app name
        app_name = self._package_to_app_name(app_name)

        # Parse date
        date_str = (
            record.get("_date")
            or record.get("date")
            or record.get("day")
            or record.get("timestamp")
        )
        usage_date = self._parse_date(date_str) if date_str else datetime.now()

        # Parse usage - may be in milliseconds or seconds
        usage_raw = (
            record.get("totalTimeInForeground")  # milliseconds
            or record.get("usageTimeMs")  # milliseconds
            or record.get("duration")  # usually seconds
            or record.get("usageMinutes")  # minutes
            or record.get("usage")  # could be minutes or seconds
            or 0
        )

        # Detect and convert units
        if isinstance(usage_raw, str):
            usage_raw = int(usage_raw)

        if usage_raw > 86400000:  # More than 24 hours in ms, likely milliseconds
            usage_minutes = usage_raw / 60000
        elif usage_raw > 86400:  # More than 24 hours in seconds
            usage_minutes = usage_raw / 60
        elif usage_raw > 1440:  # More than 24 hours in minutes (unlikely)
            usage_minutes = usage_raw / 60  # Assume seconds
        else:
            usage_minutes = usage_raw  # Assume minutes

        # Parse notifications
        notifications = int(
            record.get("notifications")
            or record.get("notificationCount")
            or 0
        )

        # Parse opens/launches
        times_opened = int(
            record.get("timesOpened")
            or record.get("launchCount")
            or record.get("opens")
            or 0
        )

        category = record.get("category") or record.get("categoryName")

        return AppUsage(
            app_name=app_name,
            usage_date=usage_date if isinstance(usage_date, datetime) else datetime.combine(usage_date, datetime.min.time()),
            usage_minutes=max(0, int(usage_minutes)),
            notifications=notifications,
            times_opened=times_opened,
            category_name=self._map_category(category) if category else None,
        )

    def _parse_xml_element(self, elem: ET.Element) -> Optional[AppUsage]:
        """Parse an XML element into an AppUsage object."""
        # Get package/app name
        app_name = (
            elem.get("package")
            or elem.get("name")
            or elem.get("app")
            or elem.text
        )

        if not app_name:
            return None

        app_name = self._package_to_app_name(app_name.strip())

        # Parse date
        date_str = elem.get("date") or elem.get("day") or elem.get("timestamp")
        last_time = elem.get("lastTimeUsed") or elem.get("lastUsed")

        if date_str:
            usage_date = self._parse_date(date_str)
        elif last_time:
            # lastTimeUsed is typically a Unix timestamp in milliseconds
            try:
                ts = int(last_time)
                if ts > 1e12:  # Milliseconds
                    usage_date = datetime.fromtimestamp(ts / 1000)
                else:
                    usage_date = datetime.fromtimestamp(ts)
            except ValueError:
                usage_date = datetime.now()
        else:
            usage_date = datetime.now()

        # Parse usage time
        usage_raw = int(
            elem.get("totalTimeInForeground")
            or elem.get("totalTime")
            or elem.get("usage")
            or elem.get("duration")
            or "0"
        )

        # Assume milliseconds if very large
        if usage_raw > 86400000:
            usage_minutes = usage_raw / 60000
        elif usage_raw > 1440:
            usage_minutes = usage_raw / 60
        else:
            usage_minutes = usage_raw

        # Parse other stats
        launch_count = int(elem.get("launchCount") or elem.get("opens") or "0")

        return AppUsage(
            app_name=app_name,
            usage_date=usage_date,
            usage_minutes=max(0, int(usage_minutes)),
            notifications=0,
            times_opened=launch_count,
        )

    def _package_to_app_name(self, package: str) -> str:
        """Convert Android package name to readable app name."""
        if not package or "." not in package:
            return package

        # Common package name mappings
        KNOWN_APPS = {
            "com.whatsapp": "WhatsApp",
            "com.facebook.katana": "Facebook",
            "com.instagram.android": "Instagram",
            "com.twitter.android": "Twitter",
            "com.google.android.youtube": "YouTube",
            "com.netflix.mediaclient": "Netflix",
            "com.spotify.music": "Spotify",
            "com.snapchat.android": "Snapchat",
            "com.tiktok.tiktok": "TikTok",
            "com.zhiliaoapp.musically": "TikTok",
            "com.google.android.gm": "Gmail",
            "com.google.android.apps.maps": "Google Maps",
            "com.google.android.apps.photos": "Google Photos",
            "com.google.android.apps.messaging": "Messages",
            "com.google.android.dialer": "Phone",
            "com.google.android.apps.docs": "Google Docs",
            "com.google.android.calendar": "Google Calendar",
            "com.amazon.mShop.android.shopping": "Amazon",
            "com.ebay.mobile": "eBay",
            "com.discord": "Discord",
            "com.slack": "Slack",
            "us.zoom.videomeetings": "Zoom",
            "com.microsoft.teams": "Microsoft Teams",
        }

        if package in KNOWN_APPS:
            return KNOWN_APPS[package]

        # Extract last part of package name and capitalize
        parts = package.split(".")
        name = parts[-1] if parts else package

        # Clean up common suffixes
        for suffix in ["android", "app", "mobile", "client"]:
            if name.lower().endswith(suffix):
                name = name[: -len(suffix)]

        # Capitalize words
        return name.title().replace("_", " ")

    def _parse_date(self, date_str: str) -> datetime:
        """Parse a date string in various formats."""
        if isinstance(date_str, datetime):
            return date_str

        # Try Unix timestamp first
        try:
            ts = int(date_str)
            if ts > 1e12:
                return datetime.fromtimestamp(ts / 1000)
            return datetime.fromtimestamp(ts)
        except ValueError:
            pass

        formats = [
            "%Y-%m-%d",
            "%Y/%m/%d",
            "%m/%d/%Y",
            "%d/%m/%Y",
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%dT%H:%M:%SZ",
            "%Y-%m-%dT%H:%M:%S.%f",
            "%Y%m%d",
        ]

        for fmt in formats:
            try:
                return datetime.strptime(date_str, fmt)
            except ValueError:
                continue

        raise ValueError(f"Cannot parse date: {date_str}")

    def _is_date_key(self, key: str) -> bool:
        """Check if a key looks like a date."""
        try:
            self._parse_date(key)
            return True
        except (ValueError, TypeError):
            return False

    def _map_category(self, android_category: str) -> str:
        """Map Android category to our internal category."""
        return self.ANDROID_CATEGORIES.get(android_category, android_category)
