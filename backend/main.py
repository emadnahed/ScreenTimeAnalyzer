"""FastAPI application entry point."""

import sys
from pathlib import Path

# Add project root to path for imports
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "src"))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.routes import (
    analytics_router,
    categories_router,
    goals_router,
    settings_router,
    tracker_router,
    usage_router,
)

app = FastAPI(
    title="ScreenTime Analyzer API",
    description="REST API for the ScreenTime Analyzer application",
    version="1.0.0",
)

# Configure CORS for Electron frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "app://.*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(analytics_router)
app.include_router(goals_router)
app.include_router(categories_router)
app.include_router(usage_router)
app.include_router(settings_router)
app.include_router(tracker_router)


@app.get("/")
def root():
    """Root endpoint."""
    return {
        "name": "ScreenTime Analyzer API",
        "version": "1.0.0",
        "status": "running",
    }


@app.get("/health")
def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000, reload=True)
