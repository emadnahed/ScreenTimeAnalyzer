"""Settings API endpoints."""

from fastapi import APIRouter

from backend.schemas.settings import (
    DataSettingsSchema,
    DisplaySettingsSchema,
    NotificationSettingsSchema,
    SettingsResponse,
    SettingsUpdate,
)
from screentime_analyzer.config.settings import (
    ConfigManager,
    DataSettings,
    DisplaySettings,
    FirstDayOfWeek,
    NotificationSettings,
    Theme,
    TimeFormat,
)

router = APIRouter(prefix="/api/settings", tags=["settings"])


def get_config_manager() -> ConfigManager:
    """Get config manager instance."""
    return ConfigManager()


@router.get("", response_model=SettingsResponse)
def get_settings() -> SettingsResponse:
    """Get current application settings."""
    config = get_config_manager().config

    return SettingsResponse(
        notification=NotificationSettingsSchema(
            enabled=config.notification.enabled,
            warning_threshold=config.notification.warning_threshold,
            sound_enabled=config.notification.sound_enabled,
        ),
        display=DisplaySettingsSchema(
            theme=config.display.theme.value,
            time_format=config.display.time_format.value,
            first_day_of_week=config.display.first_day_of_week.value,
        ),
        data=DataSettingsSchema(
            retention_days=config.data.retention_days,
            default_goal_minutes=config.data.default_goal_minutes,
            auto_backup_enabled=config.data.auto_backup_enabled,
            backup_interval_days=config.data.backup_interval_days,
        ),
        sidebar_collapsed=config.sidebar_collapsed,
        last_import_path=config.last_import_path,
    )


@router.put("", response_model=SettingsResponse)
def update_settings(settings: SettingsUpdate) -> SettingsResponse:
    """Update application settings."""
    manager = get_config_manager()

    if settings.notification:
        manager.update_notification(
            enabled=settings.notification.enabled,
            warning_threshold=settings.notification.warning_threshold,
            sound_enabled=settings.notification.sound_enabled,
        )

    if settings.display:
        manager.config.display = DisplaySettings(
            theme=Theme(settings.display.theme),
            time_format=TimeFormat(settings.display.time_format),
            first_day_of_week=FirstDayOfWeek(settings.display.first_day_of_week),
        )
        manager.save()

    if settings.data:
        manager.update_data(
            retention_days=settings.data.retention_days,
            default_goal_minutes=settings.data.default_goal_minutes,
            auto_backup_enabled=settings.data.auto_backup_enabled,
            backup_interval_days=settings.data.backup_interval_days,
        )

    if settings.sidebar_collapsed is not None:
        manager.update(sidebar_collapsed=settings.sidebar_collapsed)

    return get_settings()


@router.post("/reset", response_model=SettingsResponse)
def reset_settings() -> SettingsResponse:
    """Reset settings to defaults."""
    manager = get_config_manager()
    manager.reset_to_defaults()
    return get_settings()


@router.get("/notification", response_model=NotificationSettingsSchema)
def get_notification_settings() -> NotificationSettingsSchema:
    """Get notification settings."""
    config = get_config_manager().config
    return NotificationSettingsSchema(
        enabled=config.notification.enabled,
        warning_threshold=config.notification.warning_threshold,
        sound_enabled=config.notification.sound_enabled,
    )


@router.put("/notification", response_model=NotificationSettingsSchema)
def update_notification_settings(
    settings: NotificationSettingsSchema,
) -> NotificationSettingsSchema:
    """Update notification settings."""
    manager = get_config_manager()
    manager.update_notification(
        enabled=settings.enabled,
        warning_threshold=settings.warning_threshold,
        sound_enabled=settings.sound_enabled,
    )
    return settings


@router.get("/display", response_model=DisplaySettingsSchema)
def get_display_settings() -> DisplaySettingsSchema:
    """Get display settings."""
    config = get_config_manager().config
    return DisplaySettingsSchema(
        theme=config.display.theme.value,
        time_format=config.display.time_format.value,
        first_day_of_week=config.display.first_day_of_week.value,
    )


@router.put("/display", response_model=DisplaySettingsSchema)
def update_display_settings(settings: DisplaySettingsSchema) -> DisplaySettingsSchema:
    """Update display settings."""
    manager = get_config_manager()
    manager.config.display = DisplaySettings(
        theme=Theme(settings.theme),
        time_format=TimeFormat(settings.time_format),
        first_day_of_week=FirstDayOfWeek(settings.first_day_of_week),
    )
    manager.save()
    return settings


@router.get("/data", response_model=DataSettingsSchema)
def get_data_settings() -> DataSettingsSchema:
    """Get data settings."""
    config = get_config_manager().config
    return DataSettingsSchema(
        retention_days=config.data.retention_days,
        default_goal_minutes=config.data.default_goal_minutes,
        auto_backup_enabled=config.data.auto_backup_enabled,
        backup_interval_days=config.data.backup_interval_days,
    )


@router.put("/data", response_model=DataSettingsSchema)
def update_data_settings(settings: DataSettingsSchema) -> DataSettingsSchema:
    """Update data settings."""
    manager = get_config_manager()
    manager.update_data(
        retention_days=settings.retention_days,
        default_goal_minutes=settings.default_goal_minutes,
        auto_backup_enabled=settings.auto_backup_enabled,
        backup_interval_days=settings.backup_interval_days,
    )
    return settings
