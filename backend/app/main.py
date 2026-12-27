"""
main.py
-------
Purpose:
    Entry point for the FastAPI backend application.
    Currently includes only the Phase 1 health-check endpoint so we can verify
    that FastAPI starts correctly before adding database models and routers.

How to run (from the backend/ folder, with .venv activated):
    uvicorn app.main:app --reload
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import auth


app = FastAPI(
    title=settings.app_name,
    version="0.3.0",
    description="Backend API for employee expense tracking, approvals, budgets, and analysis.",
)

# Allow the React/Vite development server to call this API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register feature routers
app.include_router(auth.router)


@app.get("/health", tags=["System"])
def health_check() -> dict[str, str]:
    """Simple health check endpoint to confirm the API server is running."""
    return {
        "status": "ok",
        "service": "smart-expense-tracking-api",
        "phase": "1-setup",
    }
