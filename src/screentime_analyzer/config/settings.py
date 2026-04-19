"""Application configuration and settings management."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)


class Theme(Enum):
    """Application theme options."""

    LIGHT = "light"
    DARK = "dark"
    SYSTEM = "system"


class TimeFormat(Enum):
    """Time format options."""

    TWELVE_HOUR = "12h"
    TWENTY_FOUR_HOUR = "24h"


class FirstDayOfWeek(Enum):
    """First day of week options."""

    SUNDAY = "sunday"
    MONDAY = "monday"


@dataclass
class NotificationSettings:
    """Notification-related settings."""

    enabled: bool = True
    warning_threshold: int = 80  # Percentage
    sound_enabled: bool = True


@dataclass
class DisplaySettings:
    """Display-related settings."""

    theme: Theme = Theme.SYSTEM
    time_format: TimeFormat = TimeFormat.TWELVE_HOUR
    first_day_of_week: FirstDayOfWeek = FirstDayOfWeek.MONDAY


@dataclass
class DataSettings:
    """Data-related settings."""

    retention_days: int = 365
    default_goal_minutes: int = 60
    auto_backup_enabled: bool = False
    backup_interval_days: int = 7


@dataclass
class AppConfig:
    """Main application configuration."""

    notification: NotificationSettings = field(default_factory=NotificationSettings)
    display: DisplaySettings = field(default_factory=DisplaySettings)
    data: DataSettings = field(default_factory=DataSettings)
    window_width: int = 1200
    window_height: int = 800
    window_x: Optional[int] = None
    window_y: Optional[int] = None
    sidebar_collapsed: bool = False
    last_import_path: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        """Convert config to dictionary."""
        return {
            "notification": {
                "enabled": self.notification.enabled,
                "warning_threshold": self.notification.warning_threshold,
                "sound_enabled": self.notification.sound_enabled,
            },
            "display": {
                "theme": self.display.theme.value,
                "time_format": self.display.time_format.value,
                "first_day_of_week": self.display.first_day_of_week.value,
            },
            "data": {
                "retention_days": self.data.retention_days,
                "default_goal_minutes": self.data.default_goal_minutes,
                "auto_backup_enabled": self.data.auto_backup_enabled,
                "backup_interval_days": self.data.backup_interval_days,
            },
            "window_width": self.window_width,
            "window_height": self.window_height,
            "window_x": self.window_x,
            "window_y": self.window_y,
            "sidebar_collapsed": self.sidebar_collapsed,
            "last_import_path": self.last_import_path,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> AppConfig:
        """Create config from dictionary."""
        notification_data = data.get("notification", {})
        display_data = data.get("display", {})
        data_settings = data.get("data", {})

        return cls(
            notification=NotificationSettings(
                enabled=notification_data.get("enabled", True),
                warning_threshold=notification_data.get("warning_threshold", 80),
                sound_enabled=notification_data.get("sound_enabled", True),
            ),
            display=DisplaySettings(
                theme=Theme(display_data.get("theme", "system")),
                time_format=TimeFormat(display_data.get("time_format", "12h")),
                first_day_of_week=FirstDayOfWeek(display_data.get("first_day_of_week", "monday")),
            ),
            data=DataSettings(
                retention_days=data_settings.get("retention_days", 365),
                default_goal_minutes=data_settings.get("default_goal_minutes", 60),
                auto_backup_enabled=data_settings.get("auto_backup_enabled", False),
                backup_interval_days=data_settings.get("backup_interval_days", 7),
            ),
            window_width=data.get("window_width", 1200),
            window_height=data.get("window_height", 800),
            window_x=data.get("window_x"),
            window_y=data.get("window_y"),
            sidebar_collapsed=data.get("sidebar_collapsed", False),
            last_import_path=data.get("last_import_path"),
        )


class ConfigManager:
    """Manages application configuration persistence."""

    _instance: Optional[ConfigManager] = None

    def __new__(cls, config_path: Optional[Path] = None) -> ConfigManager:
        """Singleton pattern for config manager."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self, config_path: Optional[Path] = None) -> None:
        """Initialize config manager."""
        if self._initialized:
            return

        self._config_path = config_path or self._get_default_config_path()
        self._config = self._load_config()
        self._initialized = True

        logger.info(f"Config manager initialized with path: {self._config_path}")

    @staticmethod
    def _get_default_config_path() -> Path:
        """Get default config path in user data directory."""
        import platform

        system = platform.system()
        if system == "Darwin":
            base = Path.home() / "Library" / "Application Support"
        elif system == "Windows":
            base = Path(Path.home(), "AppData", "Local")
        else:
            base = Path.home() / ".config"

        app_dir = base / "ScreenTimeAnalyzer"
        app_dir.mkdir(parents=True, exist_ok=True)
        return app_dir / "config.json"

    @property
    def config(self) -> AppConfig:
        """Return current configuration."""
        return self._config

    def _load_config(self) -> AppConfig:
        """Load configuration from file."""
        if self._config_path.exists():
            try:
                with open(self._config_path, "r") as f:
                    data = json.load(f)
                logger.info("Configuration loaded from file")
                return AppConfig.from_dict(data)
            except (json.JSONDecodeError, KeyError, ValueError) as e:
                logger.warning(f"Failed to load config, using defaults: {e}")

        return AppConfig()

    def save(self) -> None:
        """Save configuration to file."""
        try:
            self._config_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self._config_path, "w") as f:
                json.dump(self._config.to_dict(), f, indent=2)
            logger.info("Configuration saved")
        except OSError as e:
            logger.error(f"Failed to save configuration: {e}")

    def update(self, **kwargs: Any) -> None:
        """Update configuration values."""
        for key, value in kwargs.items():
            if hasattr(self._config, key):
                setattr(self._config, key, value)
        self.save()

    def update_notification(self, **kwargs: Any) -> None:
        """Update notification settings."""
        for key, value in kwargs.items():
            if hasattr(self._config.notification, key):
                setattr(self._config.notification, key, value)
        self.save()

    def update_display(self, **kwargs: Any) -> None:
        """Update display settings."""
        for key, value in kwargs.items():
            if hasattr(self._config.display, key):
                setattr(self._config.display, key, value)
        self.save()

    def update_data(self, **kwargs: Any) -> None:
        """Update data settings."""
        for key, value in kwargs.items():
            if hasattr(self._config.data, key):
                setattr(self._config.data, key, value)
        self.save()

    def reset_to_defaults(self) -> None:
        """Reset configuration to defaults."""
        self._config = AppConfig()
        self.save()
        logger.info("Configuration reset to defaults")

    @classmethod
    def reset_instance(cls) -> None:
        """Reset singleton instance (mainly for testing)."""
        cls._instance = None
