"""Logging configuration for the ScreenTime Analyzer application."""

from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional


def get_log_path() -> Path:
    """Get default log file path."""
    import platform

    system = platform.system()
    if system == "Darwin":
        base = Path.home() / "Library" / "Logs"
    elif system == "Windows":
        base = Path(Path.home(), "AppData", "Local", "ScreenTimeAnalyzer", "Logs")
    else:
        base = Path.home() / ".local" / "share" / "ScreenTimeAnalyzer" / "logs"

    base.mkdir(parents=True, exist_ok=True)
    return base / "screentime_analyzer.log"


def setup_logging(
    level: int = logging.INFO,
    log_file: Optional[Path] = None,
    max_bytes: int = 5 * 1024 * 1024,  # 5 MB
    backup_count: int = 5,
    format_string: Optional[str] = None,
) -> logging.Logger:
    """
    Configure application logging with console and rotating file handlers.

    Args:
        level: Logging level (default: INFO)
        log_file: Path to log file (default: platform-specific location)
        max_bytes: Maximum size of each log file before rotation
        backup_count: Number of backup files to keep
        format_string: Custom format string for log messages

    Returns:
        Root logger configured for the application
    """
    if format_string is None:
        format_string = "%(asctime)s | %(levelname)-8s | %(name)s:%(lineno)d | %(message)s"

    # Create formatter
    formatter = logging.Formatter(format_string, datefmt="%Y-%m-%d %H:%M:%S")

    # Get root logger for our package
    root_logger = logging.getLogger("screentime_analyzer")
    root_logger.setLevel(level)

    # Remove existing handlers to avoid duplicates
    root_logger.handlers.clear()

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    # File handler with rotation
    log_path = log_file or get_log_path()
    try:
        file_handler = RotatingFileHandler(
            log_path,
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding="utf-8",
        )
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)
    except (OSError, PermissionError) as e:
        root_logger.warning(f"Could not create log file at {log_path}: {e}")

    # Reduce noise from third-party libraries
    logging.getLogger("matplotlib").setLevel(logging.WARNING)
    logging.getLogger("PIL").setLevel(logging.WARNING)

    root_logger.info(f"Logging initialized (level={logging.getLevelName(level)}, file={log_path})")

    return root_logger


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger with the application namespace.

    Args:
        name: Logger name (will be prefixed with 'screentime_analyzer.')

    Returns:
        Logger instance
    """
    if not name.startswith("screentime_analyzer"):
        name = f"screentime_analyzer.{name}"
    return logging.getLogger(name)


class LogContext:
    """Context manager for temporarily changing log level."""

    def __init__(self, logger: logging.Logger, level: int) -> None:
        self.logger = logger
        self.new_level = level
        self.old_level = logger.level

    def __enter__(self) -> logging.Logger:
        self.logger.setLevel(self.new_level)
        return self.logger

    def __exit__(self, *args: object) -> None:
        self.logger.setLevel(self.old_level)
