"""Analytics API endpoints."""

from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Query

from backend.schemas.analytics import (
    AppRankingItem,
    CategoryBreakdownItem,
    DailyStatsResponse,
    DayOfWeekAnalysis,
    DayOfWeekStats,
    PeriodComparisonResponse,
    UsageSummaryResponse,
    WeeklyTrendResponse,
)
from screentime_analyzer.core.services import AnalyticsService
from screentime_analyzer.infrastructure.database import DatabaseManager

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


def get_analytics_service() -> AnalyticsService:
    """Get analytics service instance."""
    db = DatabaseManager()
    db.initialize_database()
    return AnalyticsService(db)


@router.get("/summary", response_model=UsageSummaryResponse)
def get_usage_summary(
    start_date: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
) -> UsageSummaryResponse:
    """Get usage summary statistics for a date range."""
    service = get_analytics_service()

    # Default to last 7 days if no dates provided
    end_dt = datetime.strptime(end_date, "%Y-%m-%d") if end_date else datetime.now()
    start_dt = (
        datetime.strptime(start_date, "%Y-%m-%d")
        if start_date
        else end_dt - timedelta(days=7)
    )

    summary = service.get_usage_summary(start_dt, end_dt)

    return UsageSummaryResponse(
        total_minutes=summary.total_minutes,
        total_hours=summary.total_hours,
        avg_daily_minutes=summary.avg_daily_minutes,
        total_notifications=summary.total_notifications,
        total_opens=summary.total_opens,
        unique_apps=summary.unique_apps,
        unique_days=summary.unique_days,
        most_used_app=summary.most_used_app,
        most_used_app_minutes=summary.most_used_app_minutes,
        least_used_app=summary.least_used_app,
        least_used_app_minutes=summary.least_used_app_minutes,
        notifications_per_minute=summary.notifications_per_minute,
    )


@router.get("/daily", response_model=list[DailyStatsResponse])
def get_daily_stats(
    start_date: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
) -> list[DailyStatsResponse]:
    """Get daily statistics for a date range."""
    service = get_analytics_service()

    end_dt = datetime.strptime(end_date, "%Y-%m-%d") if end_date else datetime.now()
    start_dt = (
        datetime.strptime(start_date, "%Y-%m-%d")
        if start_date
        else end_dt - timedelta(days=30)
    )

    stats = service.get_daily_stats(start_dt, end_dt)

    return [
        DailyStatsResponse(
            date=stat.date.strftime("%Y-%m-%d"),
            total_usage_minutes=stat.total_usage_minutes,
            total_notifications=stat.total_notifications,
            total_times_opened=stat.total_times_opened,
            app_count=stat.app_count,
            top_app=stat.top_app,
            top_app_usage=stat.top_app_usage,
        )
        for stat in stats
    ]


@router.get("/category-breakdown", response_model=list[CategoryBreakdownItem])
def get_category_breakdown(
    start_date: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
) -> list[CategoryBreakdownItem]:
    """Get usage breakdown by category for pie charts."""
    service = get_analytics_service()

    end_dt = datetime.strptime(end_date, "%Y-%m-%d") if end_date else datetime.now()
    start_dt = (
        datetime.strptime(start_date, "%Y-%m-%d")
        if start_date
        else end_dt - timedelta(days=7)
    )

    breakdown = service.get_category_breakdown(start_dt, end_dt)
    total_minutes = sum(item.get("total_minutes", 0) for item in breakdown)

    return [
        CategoryBreakdownItem(
            category_id=item.get("category_id"),
            category_name=item.get("category_name", "Uncategorized"),
            color=item.get("color", "#6366f1"),
            total_minutes=item.get("total_minutes", 0),
            percentage=(
                (item.get("total_minutes", 0) / total_minutes * 100)
                if total_minutes > 0
                else 0
            ),
        )
        for item in breakdown
    ]


@router.get("/weekly-trends", response_model=list[WeeklyTrendResponse])
def get_weekly_trends(
    start_date: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
) -> list[WeeklyTrendResponse]:
    """Get weekly usage trends."""
    service = get_analytics_service()

    end_dt = datetime.strptime(end_date, "%Y-%m-%d") if end_date else datetime.now()
    start_dt = (
        datetime.strptime(start_date, "%Y-%m-%d")
        if start_date
        else end_dt - timedelta(weeks=8)
    )

    trends = service.get_weekly_trends(start_dt, end_dt)

    return [
        WeeklyTrendResponse(
            week_start=trend.week_start.strftime("%Y-%m-%d"),
            week_end=trend.week_end.strftime("%Y-%m-%d"),
            total_usage_minutes=trend.total_usage_minutes,
            avg_daily_usage=trend.avg_daily_usage,
            change_from_previous=trend.change_from_previous,
        )
        for trend in trends
    ]


@router.get("/app-rankings", response_model=list[AppRankingItem])
def get_app_rankings(
    start_date: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
    metric: str = Query("usage_minutes", description="Metric to rank by"),
    limit: int = Query(10, ge=1, le=50, description="Number of apps to return"),
) -> list[AppRankingItem]:
    """Get app rankings by a specific metric."""
    service = get_analytics_service()

    end_dt = datetime.strptime(end_date, "%Y-%m-%d") if end_date else datetime.now()
    start_dt = (
        datetime.strptime(start_date, "%Y-%m-%d")
        if start_date
        else end_dt - timedelta(days=7)
    )

    rankings = service.get_app_rankings(start_dt, end_dt, metric, limit)

    return [
        AppRankingItem(
            app_name=item.get("app_name", ""),
            total_minutes=item.get("total_minutes", 0),
            total_notifications=item.get("total_notifications", 0),
            total_opens=item.get("total_opens", 0),
            category_name=item.get("category_name"),
        )
        for item in rankings
    ]


@router.get("/day-of-week", response_model=DayOfWeekAnalysis)
def get_day_of_week_analysis(
    start_date: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
) -> DayOfWeekAnalysis:
    """Get usage analysis by day of week."""
    service = get_analytics_service()

    end_dt = datetime.strptime(end_date, "%Y-%m-%d") if end_date else datetime.now()
    start_dt = (
        datetime.strptime(start_date, "%Y-%m-%d")
        if start_date
        else end_dt - timedelta(days=30)
    )

    analysis = service.get_day_of_week_analysis(start_dt, end_dt)

    def to_stats(data: dict) -> Optional[DayOfWeekStats]:
        if not data:
            return None
        return DayOfWeekStats(
            average=data["average"],
            total=data["total"],
            max=data["max"],
            min=data["min"],
            count=data["count"],
        )

    return DayOfWeekAnalysis(
        monday=to_stats(analysis.get("Monday", {})),
        tuesday=to_stats(analysis.get("Tuesday", {})),
        wednesday=to_stats(analysis.get("Wednesday", {})),
        thursday=to_stats(analysis.get("Thursday", {})),
        friday=to_stats(analysis.get("Friday", {})),
        saturday=to_stats(analysis.get("Saturday", {})),
        sunday=to_stats(analysis.get("Sunday", {})),
    )


@router.get("/compare-periods", response_model=PeriodComparisonResponse)
def compare_periods(
    period1_start: str = Query(..., description="Period 1 start date (YYYY-MM-DD)"),
    period1_end: str = Query(..., description="Period 1 end date (YYYY-MM-DD)"),
    period2_start: str = Query(..., description="Period 2 start date (YYYY-MM-DD)"),
    period2_end: str = Query(..., description="Period 2 end date (YYYY-MM-DD)"),
) -> PeriodComparisonResponse:
    """Compare usage between two time periods."""
    service = get_analytics_service()

    p1_start = datetime.strptime(period1_start, "%Y-%m-%d")
    p1_end = datetime.strptime(period1_end, "%Y-%m-%d")
    p2_start = datetime.strptime(period2_start, "%Y-%m-%d")
    p2_end = datetime.strptime(period2_end, "%Y-%m-%d")

    comparison = service.compare_periods(p1_start, p1_end, p2_start, p2_end)

    return PeriodComparisonResponse(
        period1_start=period1_start,
        period1_end=period1_end,
        period1_total_minutes=comparison["period1"]["total_minutes"],
        period1_avg_daily=comparison["period1"]["avg_daily"],
        period2_start=period2_start,
        period2_end=period2_end,
        period2_total_minutes=comparison["period2"]["total_minutes"],
        period2_avg_daily=comparison["period2"]["avg_daily"],
        total_minutes_change_pct=comparison["changes"]["total_minutes_pct"],
        avg_daily_change_pct=comparison["changes"]["avg_daily_pct"],
    )
