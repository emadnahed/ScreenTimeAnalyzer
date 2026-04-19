"""API route modules."""

from backend.routes.analytics import router as analytics_router
from backend.routes.categories import router as categories_router
from backend.routes.goals import router as goals_router
from backend.routes.settings import router as settings_router
from backend.routes.tracker import router as tracker_router
from backend.routes.usage import router as usage_router

__all__ = [
    "analytics_router",
    "categories_router",
    "goals_router",
    "settings_router",
    "tracker_router",
    "usage_router",
]
