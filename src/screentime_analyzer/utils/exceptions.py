"""Custom exceptions for the ScreenTime Analyzer application."""

from __future__ import annotations

from typing import Any, Optional


class ScreenTimeAnalyzerError(Exception):
    """Base exception for all ScreenTime Analyzer errors."""

    def __init__(self, message: str, details: Optional[dict[str, Any]] = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


# Database Exceptions
class DatabaseError(ScreenTimeAnalyzerError):
    """Base exception for database operations."""

    pass


class DatabaseConnectionError(DatabaseError):
    """Raised when database connection fails."""

    pass


class DatabaseMigrationError(DatabaseError):
    """Raised when database migration fails."""

    pass


class RecordNotFoundError(DatabaseError):
    """Raised when a requested record is not found."""

    def __init__(self, entity: str, identifier: Any) -> None:
        super().__init__(f"{entity} with id '{identifier}' not found")
        self.entity = entity
        self.identifier = identifier


class DuplicateRecordError(DatabaseError):
    """Raised when attempting to create a duplicate record."""

    def __init__(self, entity: str, field: str, value: Any) -> None:
        super().__init__(f"{entity} with {field}='{value}' already exists")
        self.entity = entity
        self.field = field
        self.value = value


# Import Exceptions
class ImportError(ScreenTimeAnalyzerError):
    """Base exception for import operations."""

    pass


class FileNotFoundError(ImportError):
    """Raised when import file is not found."""

    def __init__(self, file_path: str) -> None:
        super().__init__(f"File not found: {file_path}")
        self.file_path = file_path


class InvalidFileFormatError(ImportError):
    """Raised when file format is invalid or unsupported."""

    def __init__(self, file_path: str, expected_format: str, actual_format: Optional[str] = None) -> None:
        message = f"Invalid file format for '{file_path}'. Expected: {expected_format}"
        if actual_format:
            message += f", got: {actual_format}"
        super().__init__(message)
        self.file_path = file_path
        self.expected_format = expected_format
        self.actual_format = actual_format


class MissingColumnsError(ImportError):
    """Raised when required columns are missing from import file."""

    def __init__(self, missing_columns: list[str], file_path: Optional[str] = None) -> None:
        message = f"Missing required columns: {', '.join(missing_columns)}"
        if file_path:
            message = f"File '{file_path}': {message}"
        super().__init__(message)
        self.missing_columns = missing_columns
        self.file_path = file_path


class DataValidationError(ImportError):
    """Raised when imported data fails validation."""

    def __init__(self, row: int, field: str, value: Any, reason: str) -> None:
        super().__init__(f"Validation failed at row {row}, field '{field}': {reason} (value: {value})")
        self.row = row
        self.field = field
        self.value = value
        self.reason = reason


# Goal Exceptions
class GoalError(ScreenTimeAnalyzerError):
    """Base exception for goal operations."""

    pass


class InvalidGoalConfigurationError(GoalError):
    """Raised when goal configuration is invalid."""

    pass


class GoalLimitExceededError(GoalError):
    """Raised when a goal limit is exceeded (for notification purposes)."""

    def __init__(self, goal_name: str, target: int, actual: int) -> None:
        percentage = (actual / target) * 100 if target > 0 else 0
        super().__init__(
            f"Goal '{goal_name}' exceeded: {actual} minutes used of {target} minute limit ({percentage:.0f}%)"
        )
        self.goal_name = goal_name
        self.target = target
        self.actual = actual
        self.percentage = percentage


# Export Exceptions
class ExportError(ScreenTimeAnalyzerError):
    """Base exception for export operations."""

    pass


class PDFGenerationError(ExportError):
    """Raised when PDF generation fails."""

    pass


class InsufficientDataError(ExportError):
    """Raised when there's not enough data to generate a report."""

    pass


# Configuration Exceptions
class ConfigurationError(ScreenTimeAnalyzerError):
    """Base exception for configuration errors."""

    pass


class InvalidSettingError(ConfigurationError):
    """Raised when a setting value is invalid."""

    def __init__(self, key: str, value: Any, expected_type: str) -> None:
        super().__init__(f"Invalid value for setting '{key}': expected {expected_type}, got {type(value).__name__}")
        self.key = key
        self.value = value
        self.expected_type = expected_type


# Notification Exceptions
class NotificationError(ScreenTimeAnalyzerError):
    """Base exception for notification operations."""

    pass


class NotificationPermissionError(NotificationError):
    """Raised when notification permissions are not granted."""

    pass
