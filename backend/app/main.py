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

import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware


app = FastAPI(
    title="Smart Expense Tracking and Financial Analysis System",
    version="0.1.0",
    description="Backend API (Phase 1 setup skeleton).",
)

# Allow the React/Vite development server to call this API.
frontend_origin = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["System"])
def health_check() -> dict[str, str]:
    """Simple health check endpoint to confirm the API server is running."""
    return {
        "status": "ok",
        "service": "smart-expense-tracking-api",
        "phase": "1-setup",
    }
