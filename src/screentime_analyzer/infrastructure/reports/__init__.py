"""Report generation infrastructure."""

from screentime_analyzer.infrastructure.reports.pdf_generator import (
    PDFReportGenerator,
    ReportConfig,
    generate_report,
)

__all__ = [
    "PDFReportGenerator",
    "ReportConfig",
    "generate_report",
]
