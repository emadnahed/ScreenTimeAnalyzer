"""Notification service for cross-platform desktop notifications."""

from __future__ import annotations

import logging
import threading
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Callable, Optional

logger = logging.getLogger(__name__)


class NotificationType(Enum):
    """Types of notifications."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    GOAL_WARNING = "goal_warning"
    GOAL_EXCEEDED = "goal_exceeded"


@dataclass
class Notification:
    """Represents a notification to be sent."""

    title: str
    message: str
    notification_type: NotificationType = NotificationType.INFO
    app_name: Optional[str] = None
    goal_name: Optional[str] = None
    timestamp: datetime = None

    def __post_init__(self) -> None:
        if self.timestamp is None:
            self.timestamp = datetime.now()


class NotificationService:
    """Service for sending cross-platform desktop notifications."""

    _instance: Optional[NotificationService] = None

    def __new__(cls) -> NotificationService:
        """Singleton pattern for notification service."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        """Initialize notification service."""
        if self._initialized:
            return

        self._enabled = True
        self._sound_enabled = True
        self._history: list[Notification] = []
        self._max_history = 100
        self._listeners: list[Callable[[Notification], None]] = []
        self._plyer_available = self._check_plyer()
        self._initialized = True

        logger.info("Notification service initialized")

    def _check_plyer(self) -> bool:
        """Check if plyer is available for notifications."""
        try:
            from plyer import notification
            return True
        except ImportError:
            logger.warning("plyer not available - notifications will be logged only")
            return False

    @property
    def enabled(self) -> bool:
        """Return whether notifications are enabled."""
        return self._enabled

    @enabled.setter
    def enabled(self, value: bool) -> None:
        """Set whether notifications are enabled."""
        self._enabled = value
        logger.info(f"Notifications {'enabled' if value else 'disabled'}")

    @property
    def sound_enabled(self) -> bool:
        """Return whether notification sounds are enabled."""
        return self._sound_enabled

    @sound_enabled.setter
    def sound_enabled(self, value: bool) -> None:
        """Set whether notification sounds are enabled."""
        self._sound_enabled = value

    def notify(
        self,
        title: str,
        message: str,
        notification_type: NotificationType = NotificationType.INFO,
        app_name: Optional[str] = None,
        goal_name: Optional[str] = None,
    ) -> None:
        """Send a notification.

        Args:
            title: Notification title
            message: Notification message
            notification_type: Type of notification
            app_name: Optional app name for context
            goal_name: Optional goal name for context
        """
        notification = Notification(
            title=title,
            message=message,
            notification_type=notification_type,
            app_name=app_name,
            goal_name=goal_name,
        )

        # Add to history
        self._history.append(notification)
        if len(self._history) > self._max_history:
            self._history = self._history[-self._max_history:]

        # Notify listeners
        for listener in self._listeners:
            try:
                listener(notification)
            except Exception as e:
                logger.error(f"Error in notification listener: {e}")

        # Send notification if enabled
        if self._enabled:
            self._send_notification(notification)

    def _send_notification(self, notification: Notification) -> None:
        """Send notification using plyer."""
        if not self._plyer_available:
            logger.info(f"[NOTIFICATION] {notification.title}: {notification.message}")
            return

        # Send in background thread to avoid blocking
        def send() -> None:
            try:
                from plyer import notification as plyer_notif

                # Determine icon based on type
                # Note: plyer uses different icon handling per platform

                plyer_notif.notify(
                    title=notification.title,
                    message=notification.message,
                    app_name="Screen Time Analyzer",
                    timeout=10,
                )

                logger.debug(f"Notification sent: {notification.title}")

            except Exception as e:
                logger.error(f"Failed to send notification: {e}")

        thread = threading.Thread(target=send, daemon=True)
        thread.start()

    def notify_goal_warning(self, goal_name: str, current: int, target: int) -> None:
        """Send a goal warning notification (80% reached).

        Args:
            goal_name: Name of the goal
            current: Current usage in minutes
            target: Target limit in minutes
        """
        percentage = int((current / target) * 100)
        self.notify(
            title=f"Goal Warning: {goal_name}",
            message=f"You've used {current} of {target} minutes ({percentage}%). Consider slowing down.",
            notification_type=NotificationType.GOAL_WARNING,
            goal_name=goal_name,
        )

    def notify_goal_exceeded(self, goal_name: str, current: int, target: int) -> None:
        """Send a goal exceeded notification.

        Args:
            goal_name: Name of the goal
            current: Current usage in minutes
            target: Target limit in minutes
        """
        over_by = current - target
        self.notify(
            title=f"Goal Exceeded: {goal_name}",
            message=f"You've exceeded your limit by {over_by} minutes. Target was {target} minutes.",
            notification_type=NotificationType.GOAL_EXCEEDED,
            goal_name=goal_name,
        )

    def add_listener(self, callback: Callable[[Notification], None]) -> None:
        """Add a notification listener."""
        self._listeners.append(callback)

    def remove_listener(self, callback: Callable[[Notification], None]) -> None:
        """Remove a notification listener."""
        if callback in self._listeners:
            self._listeners.remove(callback)

    def get_history(self, limit: int = 50) -> list[Notification]:
        """Get notification history.

        Args:
            limit: Maximum number of notifications to return

        Returns:
            List of recent notifications
        """
        return self._history[-limit:]

    def clear_history(self) -> None:
        """Clear notification history."""
        self._history.clear()

    @classmethod
    def reset_instance(cls) -> None:
        """Reset singleton instance (mainly for testing)."""
        cls._instance = None


class GoalChecker:
    """Background checker for goal limits."""

    def __init__(
        self,
        check_interval: int = 300,  # 5 minutes
    ) -> None:
        """Initialize goal checker.

        Args:
            check_interval: Seconds between checks
        """
        self._interval = check_interval
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._notification_service = NotificationService()
        self._notified_goals: set[int] = set()  # Track notified goals to avoid spam

    def start(self) -> None:
        """Start the background goal checker."""
        if self._running:
            return

        self._running = True
        self._thread = threading.Thread(target=self._check_loop, daemon=True)
        self._thread.start()
        logger.info("Goal checker started")

    def stop(self) -> None:
        """Stop the background goal checker."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=1)
        logger.info("Goal checker stopped")

    def _check_loop(self) -> None:
        """Main check loop."""
        import time

        while self._running:
            try:
                self._check_goals()
            except Exception as e:
                logger.error(f"Error checking goals: {e}")

            time.sleep(self._interval)

    def _check_goals(self) -> None:
        """Check all active goals and send notifications if needed."""
        from screentime_analyzer.core.services import GoalService
        from screentime_analyzer.infrastructure.database import DatabaseManager

        try:
            db = DatabaseManager()
            goal_service = GoalService(db)

            goals = goal_service.get_exceeded_goals_for_notification()

            for goal, notification_type in goals:
                if goal.id is None:
                    continue

                # Create unique key for tracking
                key = f"{goal.id}_{notification_type}"
                key_hash = hash(key)

                if key_hash in self._notified_goals:
                    continue

                if notification_type == "warning":
                    self._notification_service.notify_goal_warning(
                        goal.name, goal.current_progress, goal.target_minutes
                    )
                elif notification_type == "exceeded":
                    self._notification_service.notify_goal_exceeded(
                        goal.name, goal.current_progress, goal.target_minutes
                    )

                self._notified_goals.add(key_hash)

        except Exception as e:
            logger.error(f"Error in goal check: {e}")

    def reset_daily_notifications(self) -> None:
        """Reset the notified goals set (call at midnight)."""
        self._notified_goals.clear()
