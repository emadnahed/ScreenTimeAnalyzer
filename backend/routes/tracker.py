"""Real-time app tracking API endpoints."""

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, BackgroundTasks

from screentime_analyzer.core.models import AppUsage, ImportSource
from screentime_analyzer.core.repositories import UsageRepository
from screentime_analyzer.infrastructure.database import DatabaseManager
from screentime_analyzer.infrastructure.tracker import (
    get_active_app_macos,
    get_all_usage,
    get_running_apps,
    get_today_usage,
    is_tracking,
    start_tracking,
    stop_tracking,
)

router = APIRouter(prefix="/api/tracker", tags=["tracker"])

_db: Optional[DatabaseManager] = None


def get_db() -> DatabaseManager:
    """Get database manager instance."""
    global _db
    if _db is None:
        _db = DatabaseManager()
        _db.initialize_database()
    return _db


def save_usage_to_db(app_name: str, duration_seconds: float):
    """Save usage data to database when app changes."""
    db = get_db()
    repo = UsageRepository(db)

    # Check if there's already a record for today
    today = datetime.now()
    existing = repo.get_by_app_and_date(app_name, today)

    if existing:
        # Update existing record
        existing.usage_minutes += int(duration_seconds / 60)
        existing.times_opened += 1
        repo.update(existing)
    else:
        # Create new record
        usage = AppUsage(
            app_name=app_name,
            usage_date=today,
            usage_minutes=max(1, int(duration_seconds / 60)),
            notifications=0,
            times_opened=1,
            source=ImportSource.CSV,  # We could add a new source type
        )
        repo.create(usage)


@router.get("/status")
def get_tracker_status() -> dict:
    """Get current tracker status."""
    return {
        "is_tracking": is_tracking(),
        "active_app": get_active_app_macos(),
    }


@router.post("/start")
def start_tracker() -> dict:
    """Start real-time app tracking."""
    if is_tracking():
        return {"status": "already_running", "message": "Tracker is already running"}

    start_tracking(interval=5, on_update=save_usage_to_db)
    return {"status": "started", "message": "App tracking started"}


@router.post("/stop")
def stop_tracker() -> dict:
    """Stop real-time app tracking and save data."""
    if not is_tracking():
        return {"status": "not_running", "message": "Tracker was not running"}

    # Save all today's data before stopping
    _save_all_today_data()
    stop_tracking()
    return {"status": "stopped", "message": "App tracking stopped"}


@router.get("/running-apps")
def get_running_applications() -> list[dict]:
    """Get list of currently running applications."""
    apps = get_running_apps()
    # Filter to regular apps (not system processes)
    return [app for app in apps if app.get('bundle_id') or app.get('name')]


@router.get("/active-app")
def get_active_application() -> dict:
    """Get the currently active (frontmost) application."""
    app_name = get_active_app_macos()
    return {
        "app_name": app_name,
        "timestamp": datetime.now().isoformat(),
    }


@router.get("/today")
def get_today_tracking() -> dict:
    """Get today's tracked usage data."""
    usage = get_today_usage()
    return {
        "date": datetime.now().strftime("%Y-%m-%d"),
        "apps": [
            {
                "app_name": app,
                "minutes": round(data.get("minutes", 0), 1),
                "opens": data.get("opens", 0),
            }
            for app, data in usage.items()
        ],
    }


@router.post("/save")
def save_tracked_data() -> dict:
    """Save all tracked data to database."""
    count = _save_all_today_data()
    return {"status": "saved", "apps_saved": count}


def _save_all_today_data() -> int:
    """Save all today's tracked data to database."""
    db = get_db()
    repo = UsageRepository(db)
    today = datetime.now()
    usage_data = get_today_usage()
    count = 0

    for app_name, data in usage_data.items():
        minutes = int(data.get("minutes", 0))
        if minutes < 1:
            continue

        existing = repo.get_by_app_and_date(app_name, today)
        if existing:
            existing.usage_minutes = minutes
            existing.times_opened = data.get("opens", 1)
            repo.update(existing)
        else:
            usage = AppUsage(
                app_name=app_name,
                usage_date=today,
                usage_minutes=minutes,
                notifications=0,
                times_opened=data.get("opens", 1),
                source=ImportSource.CSV,
            )
            repo.create(usage)
        count += 1

    return count
