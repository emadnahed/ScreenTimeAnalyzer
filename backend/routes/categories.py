"""Categories API endpoints."""

from fastapi import APIRouter, HTTPException

from backend.schemas.categories import (
    AppMappingResponse,
    AssignAppRequest,
    CategoryCreate,
    CategoryResponse,
    CategoryUpdate,
)
from screentime_analyzer.core.services import CategoryService
from screentime_analyzer.infrastructure.database import DatabaseManager
from screentime_analyzer.utils.exceptions import DuplicateRecordError, RecordNotFoundError

router = APIRouter(prefix="/api/categories", tags=["categories"])


def get_category_service() -> CategoryService:
    """Get category service instance."""
    db = DatabaseManager()
    db.initialize_database()
    return CategoryService(db)


def category_to_response(category) -> CategoryResponse:
    """Convert Category model to response schema."""
    return CategoryResponse(
        id=category.id,
        name=category.name,
        color=category.color,
        icon=category.icon,
        is_default=category.is_default,
        sort_order=category.sort_order,
    )


@router.get("", response_model=list[CategoryResponse])
def get_categories() -> list[CategoryResponse]:
    """Get all categories."""
    service = get_category_service()
    categories = service.get_all_categories()
    return [category_to_response(cat) for cat in categories]


@router.get("/{category_id}", response_model=CategoryResponse)
def get_category(category_id: int) -> CategoryResponse:
    """Get a specific category."""
    service = get_category_service()
    category = service.get_category(category_id)

    if not category:
        raise HTTPException(status_code=404, detail=f"Category {category_id} not found")

    return category_to_response(category)


@router.post("", response_model=CategoryResponse, status_code=201)
def create_category(category_data: CategoryCreate) -> CategoryResponse:
    """Create a new category."""
    service = get_category_service()

    try:
        category = service.create_category(
            name=category_data.name,
            color=category_data.color,
            icon=category_data.icon,
        )
        return category_to_response(category)
    except DuplicateRecordError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/{category_id}", response_model=CategoryResponse)
def update_category(category_id: int, category_data: CategoryUpdate) -> CategoryResponse:
    """Update an existing category."""
    service = get_category_service()

    try:
        category = service.update_category(
            category_id=category_id,
            name=category_data.name,
            color=category_data.color,
            icon=category_data.icon,
        )
        return category_to_response(category)
    except RecordNotFoundError:
        raise HTTPException(status_code=404, detail=f"Category {category_id} not found")
    except DuplicateRecordError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/{category_id}", status_code=204)
def delete_category(category_id: int) -> None:
    """Delete a category."""
    service = get_category_service()

    try:
        service.delete_category(category_id)
    except RecordNotFoundError:
        raise HTTPException(status_code=404, detail=f"Category {category_id} not found")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/reorder", status_code=204)
def reorder_categories(category_ids: list[int]) -> None:
    """Reorder categories by setting sort_order based on list position."""
    service = get_category_service()
    service.reorder_categories(category_ids)


@router.get("/mappings/all", response_model=list[AppMappingResponse])
def get_all_app_mappings() -> list[AppMappingResponse]:
    """Get all app-to-category mappings."""
    service = get_category_service()
    mappings = service.get_all_app_mappings()

    return [
        AppMappingResponse(
            app_name=m["app_name"],
            category_id=m["category_id"],
            category_name=m["category_name"],
            category_color=m.get("color", "#6366f1"),
        )
        for m in mappings
    ]


@router.post("/mappings/assign", response_model=AppMappingResponse)
def assign_app_to_category(request: AssignAppRequest) -> AppMappingResponse:
    """Assign an app to a category."""
    service = get_category_service()

    try:
        service.assign_app_to_category(request.app_name, request.category_id)
        category = service.get_category(request.category_id)

        return AppMappingResponse(
            app_name=request.app_name,
            category_id=request.category_id,
            category_name=category.name,
            category_color=category.color,
        )
    except RecordNotFoundError:
        raise HTTPException(
            status_code=404, detail=f"Category {request.category_id} not found"
        )


@router.delete("/mappings/{app_name}", status_code=204)
def remove_app_category(app_name: str) -> None:
    """Remove the category assignment for an app."""
    service = get_category_service()
    service.remove_app_category(app_name)


@router.get("/{category_id}/apps", response_model=list[str])
def get_apps_in_category(category_id: int) -> list[str]:
    """Get all apps assigned to a category."""
    service = get_category_service()
    return service.get_apps_in_category(category_id)


@router.get("/uncategorized/apps", response_model=list[str])
def get_uncategorized_apps() -> list[str]:
    """Get list of apps without a category assignment."""
    service = get_category_service()
    return service.get_uncategorized_apps()


@router.post("/auto-categorize", response_model=dict)
def auto_categorize_apps(app_names: list[str]) -> dict:
    """Auto-categorize multiple apps."""
    service = get_category_service()
    results = service.bulk_categorize_apps(app_names)
    return {"results": results}
