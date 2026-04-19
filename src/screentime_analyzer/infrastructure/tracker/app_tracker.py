"""Real-time application usage tracker for macOS."""

from __future__ import annotations

import logging
import threading
import time
from datetime import datetime, timedelta
from typing import Callable, Optional

logger = logging.getLogger(__name__)

# Track usage in memory before persisting
_usage_data: dict[str, dict] = {}
_tracker_thread: Optional[threading.Thread] = None
_stop_event = threading.Event()
_last_app: Optional[str] = None
_last_app_start: Optional[datetime] = None


def get_active_app_macos() -> Optional[str]:
    """Get the currently active (frontmost) application on macOS."""
    try:
        from AppKit import NSWorkspace
        workspace = NSWorkspace.sharedWorkspace()
        active_app = workspace.frontmostApplication()
        if active_app:
            return active_app.localizedName()
    except ImportError:
        logger.warning("AppKit not available - using fallback")
    except Exception as e:
        logger.error(f"Error getting active app: {e}")

    # Fallback using AppleScript
    try:
        import subprocess
        script = 'tell application "System Events" to get name of first application process whose frontmost is true'
        result = subprocess.run(
            ['osascript', '-e', script],
            capture_output=True,
            text=True,
            timeout=2
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except Exception as e:
        logger.error(f"Fallback active app detection failed: {e}")

    return None


def get_running_apps() -> list[dict]:
    """Get list of currently running applications."""
    apps = []
    try:
        from AppKit import NSWorkspace
        workspace = NSWorkspace.sharedWorkspace()
        running_apps = workspace.runningApplications()

        for app in running_apps:
            if app.activationPolicy() == 0:  # Regular apps (not background)
                apps.append({
                    'name': app.localizedName(),
                    'bundle_id': app.bundleIdentifier(),
                    'is_active': app.isActive(),
                    'pid': app.processIdentifier(),
                })
    except ImportError:
        # Fallback using psutil
        import psutil
        for proc in psutil.process_iter(['pid', 'name']):
            try:
                apps.append({
                    'name': proc.info['name'],
                    'bundle_id': None,
                    'is_active': False,
                    'pid': proc.info['pid'],
                })
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
    except Exception as e:
        logger.error(f"Error getting running apps: {e}")

    return apps


def _track_loop(interval: int = 5, on_update: Optional[Callable] = None):
    """Main tracking loop that runs in background thread."""
    global _last_app, _last_app_start, _usage_data

    logger.info("App tracker started")

    while not _stop_event.is_set():
        try:
            current_app = get_active_app_macos()
            now = datetime.now()

            if current_app:
                # If app changed, record time for previous app
                if _last_app and _last_app != current_app and _last_app_start:
                    duration = (now - _last_app_start).total_seconds()
                    _record_usage(_last_app, duration)
                    if on_update:
                        on_update(_last_app, duration)

                # Update current app tracking
                if current_app != _last_app:
                    _last_app = current_app
                    _last_app_start = now
                    logger.debug(f"Switched to: {current_app}")

            _stop_event.wait(interval)

        except Exception as e:
            logger.error(f"Tracker error: {e}")
            _stop_event.wait(interval)

    # Record final app usage when stopping
    if _last_app and _last_app_start:
        duration = (datetime.now() - _last_app_start).total_seconds()
        _record_usage(_last_app, duration)

    logger.info("App tracker stopped")


def _record_usage(app_name: str, duration_seconds: float):
    """Record usage time for an app."""
    global _usage_data

    today = datetime.now().strftime("%Y-%m-%d")

    if app_name not in _usage_data:
        _usage_data[app_name] = {}

    if today not in _usage_data[app_name]:
        _usage_data[app_name][today] = {
            'minutes': 0,
            'opens': 0,
            'first_use': datetime.now(),
            'last_use': datetime.now(),
        }

    _usage_data[app_name][today]['minutes'] += duration_seconds / 60
    _usage_data[app_name][today]['opens'] += 1
    _usage_data[app_name][today]['last_use'] = datetime.now()

    logger.debug(f"Recorded {duration_seconds:.1f}s for {app_name}")


def start_tracking(interval: int = 5, on_update: Optional[Callable] = None):
    """Start the background app tracker."""
    global _tracker_thread, _stop_event

    if _tracker_thread and _tracker_thread.is_alive():
        logger.warning("Tracker already running")
        return

    _stop_event.clear()
    _tracker_thread = threading.Thread(
        target=_track_loop,
        args=(interval, on_update),
        daemon=True,
        name="AppTracker"
    )
    _tracker_thread.start()


def stop_tracking():
    """Stop the background app tracker."""
    global _tracker_thread

    _stop_event.set()
    if _tracker_thread:
        _tracker_thread.join(timeout=5)
        _tracker_thread = None


def get_today_usage() -> dict[str, dict]:
    """Get today's usage data."""
    today = datetime.now().strftime("%Y-%m-%d")
    result = {}

    for app_name, dates in _usage_data.items():
        if today in dates:
            result[app_name] = dates[today]

    return result


def get_all_usage() -> dict[str, dict]:
    """Get all recorded usage data."""
    return _usage_data.copy()


def clear_usage():
    """Clear all usage data."""
    global _usage_data
    _usage_data = {}


def is_tracking() -> bool:
    """Check if tracker is running."""
    return _tracker_thread is not None and _tracker_thread.is_alive()
