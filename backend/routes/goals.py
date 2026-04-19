"""Goals API endpoints."""

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from backend.schemas.goals import (
    GoalCreate,
    GoalHistoryItem,
    GoalProgressResponse,
    GoalResponse,
    GoalUpdate,
)
from screentime_analyzer.core.models import GoalPeriod, GoalType
from screentime_analyzer.core.services import GoalService
from screentime_analyzer.infrastructure.database import DatabaseManager
from screentime_analyzer.utils.exceptions import (
    InvalidGoalConfigurationError,
    RecordNotFoundError,
)

router = APIRouter(prefix="/api/goals", tags=["goals"])


def get_goal_service() -> GoalService:
    """Get goal service instance."""
    db = DatabaseManager()
    db.initialize_database()
    return GoalService(db)


def goal_to_response(goal) -> GoalResponse:
    """Convert Goal model to response schema."""
    return GoalResponse(
        id=goal.id,
        name=goal.name,
        goal_type=goal.goal_type.value,
        period=goal.period.value,
        target_minutes=goal.target_minutes,
        app_name=goal.app_name,
        category_id=goal.category_id,
        category_name=goal.category_name,
        start_time=goal.start_time,
        end_time=goal.end_time,
        is_active=goal.is_active,
        created_at=goal.created_at.strftime("%Y-%m-%d %H:%M:%S"),
    )


def goal_to_progress_response(goal) -> GoalProgressResponse:
    """Convert Goal model with progress to response schema."""
    return GoalProgressResponse(
        id=goal.id,
        name=goal.name,
        goal_type=goal.goal_type.value,
        period=goal.period.value,
        target_minutes=goal.target_minutes,
        app_name=goal.app_name,
        category_id=goal.category_id,
        category_name=goal.category_name,
        start_time=goal.start_time,
        end_time=goal.end_time,
        is_active=goal.is_active,
        created_at=goal.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        current_progress=goal.current_progress,
        progress_percentage=goal.progress_percentage,
        is_exceeded=goal.is_exceeded,
        is_warning=goal.is_warning,
    )


@router.get("", response_model=list[GoalProgressResponse])
def get_goals(
    active_only: bool = Query(True, description="Only return active goals"),
    with_progress: bool = Query(True, description="Include current progress"),
    target_date: Optional[str] = Query(None, description="Date for progress (YYYY-MM-DD)"),
) -> list[GoalProgressResponse]:
    """Get all goals with optional progress."""
    service = get_goal_service()

    if with_progress:
        target_dt = (
            datetime.strptime(target_date, "%Y-%m-%d") if target_date else datetime.now()
        )
        goals = service.get_goals_with_progress(target_dt)
    else:
        goals = service.get_all_goals(active_only)

    return [goal_to_progress_response(goal) for goal in goals]


@router.get("/{goal_id}", response_model=GoalProgressResponse)
def get_goal(
    goal_id: int,
    target_date: Optional[str] = Query(None, description="Date for progress (YYYY-MM-DD)"),
) -> GoalProgressResponse:
    """Get a specific goal with progress."""
    service = get_goal_service()

    try:
        target_dt = (
            datetime.strptime(target_date, "%Y-%m-%d") if target_date else datetime.now()
        )
        goal = service.get_goal_progress(goal_id, target_dt)
        return goal_to_progress_response(goal)
    except RecordNotFoundError:
        raise HTTPException(status_code=404, detail=f"Goal {goal_id} not found")


@router.post("", response_model=GoalResponse, status_code=201)
def create_goal(goal_data: GoalCreate) -> GoalResponse:
    """Create a new goal."""
    service = get_goal_service()

    try:
        goal = service.create_goal(
            name=goal_data.name,
            target_minutes=goal_data.target_minutes,
            goal_type=GoalType(goal_data.goal_type),
            period=GoalPeriod(goal_data.period),
            app_name=goal_data.app_name,
            category_id=goal_data.category_id,
            start_time=goal_data.start_time,
            end_time=goal_data.end_time,
        )
        return goal_to_response(goal)
    except InvalidGoalConfigurationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RecordNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.put("/{goal_id}", response_model=GoalResponse)
def update_goal(goal_id: int, goal_data: GoalUpdate) -> GoalResponse:
    """Update an existing goal."""
    service = get_goal_service()

    try:
        goal = service.update_goal(
            goal_id=goal_id,
            name=goal_data.name,
            target_minutes=goal_data.target_minutes,
            start_time=goal_data.start_time,
            end_time=goal_data.end_time,
            is_active=goal_data.is_active,
        )
        return goal_to_response(goal)
    except RecordNotFoundError:
        raise HTTPException(status_code=404, detail=f"Goal {goal_id} not found")
    except InvalidGoalConfigurationError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/{goal_id}", status_code=204)
def delete_goal(goal_id: int) -> None:
    """Delete a goal."""
    service = get_goal_service()

    try:
        service.delete_goal(goal_id)
    except RecordNotFoundError:
        raise HTTPException(status_code=404, detail=f"Goal {goal_id} not found")


@router.post("/{goal_id}/activate", response_model=GoalResponse)
def activate_goal(goal_id: int) -> GoalResponse:
    """Activate a goal."""
    service = get_goal_service()

    try:
        service.activate_goal(goal_id)
        goal = service.get_goal(goal_id)
        return goal_to_response(goal)
    except RecordNotFoundError:
        raise HTTPException(status_code=404, detail=f"Goal {goal_id} not found")


@router.post("/{goal_id}/deactivate", response_model=GoalResponse)
def deactivate_goal(goal_id: int) -> GoalResponse:
    """Deactivate a goal."""
    service = get_goal_service()

    try:
        service.deactivate_goal(goal_id)
        goal = service.get_goal(goal_id)
        return goal_to_response(goal)
    except RecordNotFoundError:
        raise HTTPException(status_code=404, detail=f"Goal {goal_id} not found")


@router.get("/{goal_id}/history", response_model=list[GoalHistoryItem])
def get_goal_history(
    goal_id: int,
    start_date: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
) -> list[GoalHistoryItem]:
    """Get progress history for a goal."""
    service = get_goal_service()

    start_dt = datetime.strptime(start_date, "%Y-%m-%d") if start_date else None
    end_dt = datetime.strptime(end_date, "%Y-%m-%d") if end_date else None

    try:
        history = service.get_goal_history(goal_id, start_dt, end_dt)
        return [
            GoalHistoryItem(
                log_date=log.log_date.strftime("%Y-%m-%d"),
                target_minutes=log.target_minutes,
                actual_minutes=log.actual_minutes,
                was_exceeded=log.was_exceeded,
                adherence_percentage=log.adherence_percentage,
            )
            for log in history
        ]
    except RecordNotFoundError:
        raise HTTPException(status_code=404, detail=f"Goal {goal_id} not found")


@router.get("/{goal_id}/adherence-rate")
def get_goal_adherence_rate(
    goal_id: int,
    start_date: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
) -> dict:
    """Get the adherence rate for a goal."""
    service = get_goal_service()

    start_dt = datetime.strptime(start_date, "%Y-%m-%d") if start_date else None
    end_dt = datetime.strptime(end_date, "%Y-%m-%d") if end_date else None

    rate = service.get_goal_adherence_rate(goal_id, start_dt, end_dt)
    return {"goal_id": goal_id, "adherence_rate": rate}


@router.get("/suggest/target")
def suggest_goal_target(
    app_name: Optional[str] = Query(None, description="App name for suggestion"),
    category_id: Optional[int] = Query(None, description="Category ID for suggestion"),
) -> dict:
    """Get a suggested goal target based on historical usage."""
    service = get_goal_service()
    suggested = service.suggest_goal_target(app_name, category_id)
    return {"suggested_target_minutes": suggested}
