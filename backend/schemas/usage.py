"""Usage-related schemas."""

from typing import Any, Optional

from pydantic import BaseModel


class UsageRecordResponse(BaseModel):
    """Usage record response."""

    id: int
    app_name: str
    category_id: Optional[int] = None
    category_name: Optional[str] = None
    usage_date: str
    usage_minutes: int
    notifications: int
    times_opened: int


class UsageQueryParams(BaseModel):
    """Query parameters for usage endpoint."""

    start_date: Optional[str] = None
    end_date: Optional[str] = None
    app_name: Optional[str] = None
    category_id: Optional[int] = None
    limit: int = 100
    offset: int = 0


class ImportResponse(BaseModel):
    """Import operation response."""

    success: bool
    records_imported: int
    records_skipped: int
    status: str
    error_message: Optional[str] = None


class ImportValidationResponse(BaseModel):
    """Import validation response."""

    valid: bool
    row_count: int
    columns_found: list[str]
    columns_mapped: dict[str, str]
    missing_columns: list[str]
    sample_data: list[dict[str, Any]]
    errors: list[str]
    date_format_detected: Optional[str] = None


class ImportHistoryResponse(BaseModel):
    """Import history record."""

    id: int
    source_type: str
    file_path: str
    records_imported: int
    records_skipped: int
    import_date: str
    status: str
    error_message: Optional[str] = None
