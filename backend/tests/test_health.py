"""
test_health.py
--------------
Purpose:
    Verify that the FastAPI application starts properly and the GET /health
    endpoint returns HTTP 200 with the expected JSON payload.

How to run (from the project root, with .venv activated):
    pytest backend/tests/test_health.py -v
"""

from pathlib import Path
import sys

from fastapi.testclient import TestClient

# Add backend/ to Python's import path so "from app.main import app" works
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app


client = TestClient(app)


def test_health_endpoint_returns_ok() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "smart-expense-tracking-api",
        "phase": "1-setup",
    }
