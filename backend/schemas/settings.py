"""Settings-related schemas."""

from typing import Optional

from pydantic import BaseModel, Field


class NotificationSettingsSchema(BaseModel):
    """Notification settings schema."""

    enabled: bool = True
    warning_threshold: int = Field(default=80, ge=0, le=100)
    sound_enabled: bool = True


class DisplaySettingsSchema(BaseModel):
    """Display settings schema."""

    theme: str = Field(default="system", pattern="^(light|dark|system)$")
    time_format: str = Field(default="12h", pattern="^(12h|24h)$")
    first_day_of_week: str = Field(default="monday", pattern="^(sunday|monday)$")


class DataSettingsSchema(BaseModel):
    """Data settings schema."""

    retention_days: int = Field(default=365, ge=30, le=3650)
    default_goal_minutes: int = Field(default=60, ge=5, le=1440)
    auto_backup_enabled: bool = False
    backup_interval_days: int = Field(default=7, ge=1, le=30)


class SettingsResponse(BaseModel):
    """Full settings response."""

    notification: NotificationSettingsSchema
    display: DisplaySettingsSchema
    data: DataSettingsSchema
    sidebar_collapsed: bool = False
    last_import_path: Optional[str] = None


class SettingsUpdate(BaseModel):
    """Settings update schema."""

    notification: Optional[NotificationSettingsSchema] = None
    display: Optional[DisplaySettingsSchema] = None
    data: Optional[DataSettingsSchema] = None
    sidebar_collapsed: Optional[bool] = None
