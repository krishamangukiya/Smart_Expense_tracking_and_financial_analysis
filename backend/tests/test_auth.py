"""
test_auth.py
------------
Purpose:
    Integration tests verifying login, JWT validation, and backend role-based
    access control (RBAC) for Admin, Department Manager, and Employee against
    the seeded PostgreSQL database.

How to run (from the project root, with .venv activated):
    pytest backend/tests/test_auth.py -v
"""

import os
from pathlib import Path
import sys

from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app


client = TestClient(app)
DEMO_PASSWORD = os.getenv("DEMO_USER_PASSWORD", "DemoPass@123")

ADMIN_EMAIL = "admin@demo.example"
MANAGER_EMAIL = "manager.engineering@demo.example"
EMPLOYEE_EMAIL = "christelle_wiza83@example.com"


def login_token(email: str, password: str = DEMO_PASSWORD) -> tuple[str, dict]:
    resp = client.post("/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["token_type"] == "bearer"
    assert "password_hash" not in body["user"]
    return body["access_token"], body["user"]


def test_login_works_for_all_three_roles() -> None:
    _, admin = login_token(ADMIN_EMAIL)
    assert admin["role"] == "admin"
    assert admin["department_id"] is None

    _, manager = login_token(MANAGER_EMAIL)
    assert manager["role"] == "manager"
    assert manager["department_name"] == "Engineering"

    _, employee = login_token(EMPLOYEE_EMAIL)
    assert employee["role"] == "employee"
    assert employee["department_id"] is not None


def test_login_is_case_insensitive_on_email() -> None:
    resp = client.post(
        "/auth/login", json={"email": "ADMIN@DEMO.EXAMPLE", "password": DEMO_PASSWORD}
    )
    assert resp.status_code == 200
    assert resp.json()["user"]["role"] == "admin"


def test_login_rejects_wrong_password_and_unknown_email() -> None:
    wrong_pw = client.post(
        "/auth/login", json={"email": ADMIN_EMAIL, "password": "WrongPassword!"}
    )
    unknown = client.post(
        "/auth/login", json={"email": "nobody@demo.example", "password": DEMO_PASSWORD}
    )
    assert wrong_pw.status_code == 401
    assert unknown.status_code == 401
    # Generic message avoids leaking which emails exist
    assert wrong_pw.json()["detail"] == unknown.json()["detail"]


def test_me_requires_valid_token() -> None:
    assert client.get("/auth/me").status_code == 401
    bad = client.get("/auth/me", headers={"Authorization": "Bearer not-a-real-jwt"})
    assert bad.status_code == 401

    token, _ = login_token(MANAGER_EMAIL)
    ok = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert ok.status_code == 200
    assert ok.json()["email"] == MANAGER_EMAIL


def test_backend_enforces_role_restrictions() -> None:
    admin_tok, _ = login_token(ADMIN_EMAIL)
    mgr_tok, _ = login_token(MANAGER_EMAIL)
    emp_tok, _ = login_token(EMPLOYEE_EMAIL)

    matrix = [
        (admin_tok, "/auth/check/admin", 200),
        (admin_tok, "/auth/check/manager", 403),
        (admin_tok, "/auth/check/employee", 403),
        (mgr_tok, "/auth/check/admin", 403),
        (mgr_tok, "/auth/check/manager", 200),
        (mgr_tok, "/auth/check/employee", 403),
        (emp_tok, "/auth/check/admin", 403),
        (emp_tok, "/auth/check/manager", 403),
        (emp_tok, "/auth/check/employee", 200),
    ]
    for token, url, expected_status in matrix:
        resp = client.get(url, headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == expected_status, f"{url} returned {resp.status_code}"
