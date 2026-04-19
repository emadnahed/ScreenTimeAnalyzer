"""PDF report generator for screen time data."""

from __future__ import annotations

import io
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)


@dataclass
class ReportConfig:
    """Configuration for report generation."""

    title: str = "Screen Time Report"
    include_summary: bool = True
    include_daily_breakdown: bool = True
    include_app_breakdown: bool = True
    include_category_breakdown: bool = True
    include_trends: bool = True
    include_goals: bool = True
    include_charts: bool = True


class PDFReportGenerator:
    """Generator for PDF screen time reports.

    Uses ReportLab for PDF generation with matplotlib for charts.
    """

    def __init__(self) -> None:
        """Initialize PDF report generator."""
        self._check_dependencies()

    def _check_dependencies(self) -> bool:
        """Check if required dependencies are available."""
        try:
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import letter
            from reportlab.platypus import SimpleDocTemplate
            return True
        except ImportError:
            logger.warning("ReportLab not installed. PDF generation unavailable.")
            return False

    def generate_report(
        self,
        start_date: datetime,
        end_date: datetime,
        output_path: str,
        config: Optional[ReportConfig] = None,
    ) -> str:
        """Generate a PDF report for the specified date range.

        Args:
            start_date: Start of the reporting period
            end_date: End of the reporting period
            output_path: Path where the PDF will be saved
            config: Report configuration options

        Returns:
            Path to the generated PDF file
        """
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.platypus import (
            SimpleDocTemplate,
            Paragraph,
            Spacer,
            Table,
            TableStyle,
            Image,
            PageBreak,
        )

        config = config or ReportConfig()

        # Load data
        from screentime_analyzer.core.services import AnalyticsService, GoalService
        from screentime_analyzer.infrastructure.database import DatabaseManager

        db = DatabaseManager()
        analytics = AnalyticsService(db)
        goal_service = GoalService(db)

        # Create document
        doc = SimpleDocTemplate(
            output_path,
            pagesize=letter,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=72,
        )

        # Get styles
        styles = getSampleStyleSheet()
        title_style = styles["Heading1"]
        heading_style = styles["Heading2"]
        normal_style = styles["Normal"]

        # Build content
        story = []

        # Title
        story.append(Paragraph(config.title, title_style))
        story.append(Spacer(1, 12))

        # Date range
        date_range = f"{start_date.strftime('%B %d, %Y')} - {end_date.strftime('%B %d, %Y')}"
        story.append(Paragraph(f"Report Period: {date_range}", normal_style))
        story.append(Paragraph(f"Generated: {datetime.now().strftime('%B %d, %Y at %I:%M %p')}", normal_style))
        story.append(Spacer(1, 24))

        # Summary section
        if config.include_summary:
            story.extend(self._build_summary_section(
                analytics, start_date, end_date, heading_style, normal_style
            ))

        # Daily breakdown section
        if config.include_daily_breakdown:
            story.append(PageBreak())
            story.extend(self._build_daily_section(
                analytics, start_date, end_date, heading_style
            ))

        # App breakdown section
        if config.include_app_breakdown:
            story.extend(self._build_app_section(
                analytics, start_date, end_date, heading_style
            ))

        # Category breakdown section
        if config.include_category_breakdown:
            story.extend(self._build_category_section(
                analytics, start_date, end_date, heading_style
            ))

        # Trends section
        if config.include_trends:
            story.extend(self._build_trends_section(
                analytics, start_date, end_date, heading_style, normal_style
            ))

        # Goals section
        if config.include_goals:
            story.extend(self._build_goals_section(
                goal_service, heading_style
            ))

        # Build PDF
        doc.build(story)

        logger.info(f"PDF report generated: {output_path}")
        return output_path

    def _build_summary_section(
        self,
        analytics: Any,
        start_date: datetime,
        end_date: datetime,
        heading_style: Any,
        normal_style: Any,
    ) -> list:
        """Build the summary section."""
        from reportlab.platypus import Paragraph, Spacer, Table, TableStyle
        from reportlab.lib import colors

        story = []
        story.append(Paragraph("Summary", heading_style))
        story.append(Spacer(1, 12))

        summary = analytics.get_usage_summary(start_date, end_date)

        total_hours = summary.total_minutes // 60
        total_mins = summary.total_minutes % 60
        avg_hours = int(summary.avg_daily_minutes) // 60
        avg_mins = int(summary.avg_daily_minutes) % 60

        data = [
            ["Metric", "Value"],
            ["Total Screen Time", f"{total_hours}h {total_mins}m"],
            ["Daily Average", f"{avg_hours}h {avg_mins}m"],
            ["Total Notifications", f"{summary.total_notifications:,}"],
            ["Unique Apps Used", str(summary.unique_apps)],
            ["Most Used App", summary.most_used_app or "N/A"],
        ]

        table = Table(data, colWidths=[200, 200])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#6366f1")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("ALIGN", (0, 0), (-1, -1), "LEFT"),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 12),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 12),
            ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#f8fafc")),
            ("GRID", (0, 0), (-1, -1), 1, colors.HexColor("#e2e8f0")),
            ("FONTSIZE", (0, 1), (-1, -1), 10),
            ("TOPPADDING", (0, 1), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 1), (-1, -1), 8),
        ]))

        story.append(table)
        story.append(Spacer(1, 24))

        return story

    def _build_daily_section(
        self,
        analytics: Any,
        start_date: datetime,
        end_date: datetime,
        heading_style: Any,
    ) -> list:
        """Build the daily breakdown section."""
        from reportlab.platypus import Paragraph, Spacer, Table, TableStyle
        from reportlab.lib import colors

        story = []
        story.append(Paragraph("Daily Breakdown", heading_style))
        story.append(Spacer(1, 12))

        daily_stats = analytics.get_daily_stats(start_date, end_date)

        if not daily_stats:
            story.append(Paragraph("No data available for this period.", None))
            story.append(Spacer(1, 24))
            return story

        data = [["Date", "Screen Time", "Apps Used", "Notifications"]]

        for stat in daily_stats[-14:]:  # Last 14 days
            hours = stat.total_usage_minutes // 60
            mins = stat.total_usage_minutes % 60
            data.append([
                stat.date.strftime("%m/%d/%Y"),
                f"{hours}h {mins}m",
                str(stat.unique_apps),
                str(stat.total_notifications),
            ])

        table = Table(data, colWidths=[120, 100, 100, 100])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#6366f1")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 10),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 10),
            ("BACKGROUND", (0, 1), (-1, -1), colors.white),
            ("GRID", (0, 0), (-1, -1), 1, colors.HexColor("#e2e8f0")),
            ("FONTSIZE", (0, 1), (-1, -1), 9),
            ("TOPPADDING", (0, 1), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 1), (-1, -1), 6),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ]))

        story.append(table)
        story.append(Spacer(1, 24))

        return story

    def _build_app_section(
        self,
        analytics: Any,
        start_date: datetime,
        end_date: datetime,
        heading_style: Any,
    ) -> list:
        """Build the app breakdown section."""
        from reportlab.platypus import Paragraph, Spacer, Table, TableStyle
        from reportlab.lib import colors

        story = []
        story.append(Paragraph("Top Apps", heading_style))
        story.append(Spacer(1, 12))

        app_totals = analytics.get_top_apps(start_date, end_date, limit=10)

        if not app_totals:
            story.append(Paragraph("No app data available.", None))
            story.append(Spacer(1, 24))
            return story

        data = [["Rank", "App", "Time", "% of Total"]]

        total_minutes = sum(app.get("total_minutes", 0) for app in app_totals)

        for i, app in enumerate(app_totals, 1):
            minutes = app.get("total_minutes", 0)
            hours = minutes // 60
            mins = minutes % 60
            pct = (minutes / total_minutes * 100) if total_minutes > 0 else 0

            data.append([
                str(i),
                app.get("app_name", "Unknown")[:30],
                f"{hours}h {mins}m",
                f"{pct:.1f}%",
            ])

        table = Table(data, colWidths=[50, 200, 100, 80])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#6366f1")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("ALIGN", (0, 0), (0, -1), "CENTER"),
            ("ALIGN", (2, 0), (-1, -1), "CENTER"),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 10),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 10),
            ("BACKGROUND", (0, 1), (-1, -1), colors.white),
            ("GRID", (0, 0), (-1, -1), 1, colors.HexColor("#e2e8f0")),
            ("FONTSIZE", (0, 1), (-1, -1), 9),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ]))

        story.append(table)
        story.append(Spacer(1, 24))

        return story

    def _build_category_section(
        self,
        analytics: Any,
        start_date: datetime,
        end_date: datetime,
        heading_style: Any,
    ) -> list:
        """Build the category breakdown section."""
        from reportlab.platypus import Paragraph, Spacer, Table, TableStyle
        from reportlab.lib import colors

        story = []
        story.append(Paragraph("By Category", heading_style))
        story.append(Spacer(1, 12))

        categories = analytics.get_category_breakdown(start_date, end_date)

        if not categories:
            story.append(Paragraph("No category data available.", None))
            story.append(Spacer(1, 24))
            return story

        data = [["Category", "Time", "% of Total", "Apps"]]

        total_minutes = sum(cat.get("total_minutes", 0) for cat in categories)

        for cat in categories:
            minutes = cat.get("total_minutes", 0)
            hours = minutes // 60
            mins = minutes % 60
            pct = (minutes / total_minutes * 100) if total_minutes > 0 else 0

            data.append([
                cat.get("category_name", "Uncategorized"),
                f"{hours}h {mins}m",
                f"{pct:.1f}%",
                str(cat.get("app_count", 0)),
            ])

        table = Table(data, colWidths=[150, 100, 100, 80])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#6366f1")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("ALIGN", (1, 0), (-1, -1), "CENTER"),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 10),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 10),
            ("BACKGROUND", (0, 1), (-1, -1), colors.white),
            ("GRID", (0, 0), (-1, -1), 1, colors.HexColor("#e2e8f0")),
            ("FONTSIZE", (0, 1), (-1, -1), 9),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ]))

        story.append(table)
        story.append(Spacer(1, 24))

        return story

    def _build_trends_section(
        self,
        analytics: Any,
        start_date: datetime,
        end_date: datetime,
        heading_style: Any,
        normal_style: Any,
    ) -> list:
        """Build the trends section."""
        from reportlab.platypus import Paragraph, Spacer

        story = []
        story.append(Paragraph("Trends", heading_style))
        story.append(Spacer(1, 12))

        # Compare to previous period
        period_days = (end_date - start_date).days
        prev_start = start_date - timedelta(days=period_days)
        prev_end = start_date

        comparison = analytics.compare_periods(prev_start, prev_end, start_date, end_date)
        changes = comparison.get("changes", {})

        total_change = changes.get("total_minutes_pct")
        if total_change is not None:
            direction = "increase" if total_change > 0 else "decrease"
            story.append(Paragraph(
                f"Your screen time has shown a <b>{abs(total_change):.1f}% {direction}</b> compared to the previous period.",
                normal_style
            ))
        else:
            story.append(Paragraph("No comparison data available.", normal_style))

        # Day of week analysis
        day_analysis = analytics.get_day_of_week_analysis(start_date, end_date)
        if day_analysis:
            sorted_days = sorted(
                day_analysis.items(),
                key=lambda x: x[1].get("average", 0),
                reverse=True
            )
            if sorted_days:
                highest_day = sorted_days[0][0]
                lowest_day = sorted_days[-1][0]

                story.append(Spacer(1, 12))
                story.append(Paragraph(
                    f"Your highest usage day is typically <b>{highest_day}</b>, "
                    f"while <b>{lowest_day}</b> tends to have the lowest usage.",
                    normal_style
                ))

        story.append(Spacer(1, 24))

        return story

    def _build_goals_section(
        self,
        goal_service: Any,
        heading_style: Any,
    ) -> list:
        """Build the goals section."""
        from reportlab.platypus import Paragraph, Spacer, Table, TableStyle
        from reportlab.lib import colors

        story = []
        story.append(Paragraph("Goals", heading_style))
        story.append(Spacer(1, 12))

        goals = goal_service.get_goals_with_progress()

        if not goals:
            story.append(Paragraph("No goals configured.", None))
            story.append(Spacer(1, 24))
            return story

        data = [["Goal", "Target", "Current", "Status"]]

        for goal in goals:
            target_hours = goal.target_minutes // 60
            target_mins = goal.target_minutes % 60
            current_hours = goal.current_progress // 60
            current_mins = goal.current_progress % 60

            if goal.is_exceeded:
                status = "Exceeded"
            elif goal.is_warning:
                status = "Warning"
            else:
                status = "On Track"

            data.append([
                goal.name[:25],
                f"{target_hours}h {target_mins}m",
                f"{current_hours}h {current_mins}m",
                status,
            ])

        table = Table(data, colWidths=[150, 100, 100, 80])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#6366f1")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("ALIGN", (1, 0), (-1, -1), "CENTER"),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 10),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 10),
            ("BACKGROUND", (0, 1), (-1, -1), colors.white),
            ("GRID", (0, 0), (-1, -1), 1, colors.HexColor("#e2e8f0")),
            ("FONTSIZE", (0, 1), (-1, -1), 9),
        ]))

        story.append(table)
        story.append(Spacer(1, 24))

        return story


def generate_report(
    start_date: datetime,
    end_date: datetime,
    output_path: str,
    config: Optional[ReportConfig] = None,
) -> str:
    """Convenience function to generate a PDF report.

    Args:
        start_date: Start of the reporting period
        end_date: End of the reporting period
        output_path: Path where the PDF will be saved
        config: Report configuration options

    Returns:
        Path to the generated PDF file
    """
    generator = PDFReportGenerator()
    return generator.generate_report(start_date, end_date, output_path, config)
