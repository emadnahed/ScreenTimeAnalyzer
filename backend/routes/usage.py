"""Usage API endpoints."""

import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, File, HTTPException, Query, UploadFile

from backend.schemas.usage import (
    ImportHistoryResponse,
    ImportResponse,
    ImportValidationResponse,
    UsageRecordResponse,
)
from screentime_analyzer.core.repositories import UsageRepository
from screentime_analyzer.infrastructure.database import DatabaseManager
from screentime_analyzer.infrastructure.importers.csv_importer import CSVImporter
from screentime_analyzer.utils.exceptions import (
    InvalidFileFormatError,
    MissingColumnsError,
)

router = APIRouter(prefix="/api/usage", tags=["usage"])


def get_db() -> DatabaseManager:
    """Get database manager instance."""
    db = DatabaseManager()
    db.initialize_database()
    return db


@router.get("/date-range")
def get_date_range() -> dict:
    """Get the date range of available usage data."""
    db = get_db()
    usage_repo = UsageRepository(db)

    # Get min and max dates from usage data
    query = """
        SELECT MIN(usage_date) as min_date, MAX(usage_date) as max_date
        FROM app_usage
    """
    result = db.fetch_one(query)

    if result and result["min_date"] and result["max_date"]:
        return {
            "start_date": result["min_date"].split(" ")[0] if isinstance(result["min_date"], str) else result["min_date"].strftime("%Y-%m-%d"),
            "end_date": result["max_date"].split(" ")[0] if isinstance(result["max_date"], str) else result["max_date"].strftime("%Y-%m-%d"),
            "has_data": True,
        }

    # No data - return last 7 days
    end = datetime.now()
    start = end - timedelta(days=7)
    return {
        "start_date": start.strftime("%Y-%m-%d"),
        "end_date": end.strftime("%Y-%m-%d"),
        "has_data": False,
    }


@router.get("", response_model=list[UsageRecordResponse])
def get_usage_records(
    start_date: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
    app_name: Optional[str] = Query(None, description="Filter by app name"),
    category_id: Optional[int] = Query(None, description="Filter by category ID"),
    limit: int = Query(100, ge=1, le=1000, description="Number of records to return"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
) -> list[UsageRecordResponse]:
    """Get usage records with optional filters."""
    db = get_db()
    usage_repo = UsageRepository(db)

    end_dt = datetime.strptime(end_date, "%Y-%m-%d") if end_date else datetime.now()
    start_dt = (
        datetime.strptime(start_date, "%Y-%m-%d")
        if start_date
        else end_dt - timedelta(days=30)
    )

    if app_name:
        usages = usage_repo.get_by_app(app_name)
        usages = [u for u in usages if start_dt <= u.usage_date <= end_dt]
    else:
        usages = usage_repo.get_by_date_range(start_dt, end_dt, category_id=category_id)

    # Apply pagination
    usages = usages[offset : offset + limit]

    return [
        UsageRecordResponse(
            id=u.id,
            app_name=u.app_name,
            category_id=u.category_id,
            category_name=u.category_name,
            usage_date=u.usage_date.strftime("%Y-%m-%d"),
            usage_minutes=u.usage_minutes,
            notifications=u.notifications,
            times_opened=u.times_opened,
        )
        for u in usages
    ]


@router.get("/apps", response_model=list[str])
def get_unique_apps() -> list[str]:
    """Get list of unique app names."""
    db = get_db()
    usage_repo = UsageRepository(db)
    return usage_repo.get_unique_apps()


@router.post("/import/csv", response_model=ImportResponse)
async def import_csv_file(
    file: UploadFile = File(...),
    auto_categorize: bool = Query(True, description="Auto-categorize apps"),
    date_format: Optional[str] = Query(None, description="Date format (e.g., '%m/%d/%Y')"),
) -> ImportResponse:
    """Import a CSV file."""
    db = get_db()
    importer = CSVImporter(db)

    # Save uploaded file temporarily
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".csv") as tmp_file:
            content = await file.read()
            tmp_file.write(content)
            tmp_path = Path(tmp_file.name)

        # Import the file
        history = importer.import_file(tmp_path, auto_categorize, date_format)

        return ImportResponse(
            success=history.status.value != "failed",
            records_imported=history.records_imported,
            records_skipped=history.records_skipped,
            status=history.status.value,
            error_message=history.error_message,
        )

    except InvalidFileFormatError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except MissingColumnsError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Import failed: {str(e)}")
    finally:
        # Clean up temp file
        if tmp_path and tmp_path.exists():
            tmp_path.unlink()


@router.post("/import/validate", response_model=ImportValidationResponse)
async def validate_csv_file(file: UploadFile = File(...)) -> ImportValidationResponse:
    """Validate a CSV file before importing."""
    db = get_db()
    importer = CSVImporter(db)

    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".csv") as tmp_file:
            content = await file.read()
            tmp_file.write(content)
            tmp_path = Path(tmp_file.name)

        result = importer.validate_file(tmp_path)

        return ImportValidationResponse(
            valid=result["valid"],
            row_count=result["row_count"],
            columns_found=result["columns_found"],
            columns_mapped=result["columns_mapped"],
            missing_columns=result["missing_columns"],
            sample_data=result["sample_data"],
            errors=result["errors"],
            date_format_detected=result["date_format_detected"],
        )

    except Exception as e:
        return ImportValidationResponse(
            valid=False,
            row_count=0,
            columns_found=[],
            columns_mapped={},
            missing_columns=[],
            sample_data=[],
            errors=[str(e)],
            date_format_detected=None,
        )
    finally:
        if tmp_path and tmp_path.exists():
            tmp_path.unlink()


@router.get("/import/history", response_model=list[ImportHistoryResponse])
def get_import_history(
    limit: int = Query(10, ge=1, le=100, description="Number of records to return"),
) -> list[ImportHistoryResponse]:
    """Get import history."""
    db = get_db()
    importer = CSVImporter(db)
    history = importer.get_import_history(limit)

    return [
        ImportHistoryResponse(
            id=h.id,
            source_type=h.source_type.value,
            file_path=h.file_path,
            records_imported=h.records_imported,
            records_skipped=h.records_skipped,
            import_date=h.import_date.strftime("%Y-%m-%d %H:%M:%S"),
            status=h.status.value,
            error_message=h.error_message,
        )
        for h in history
    ]
