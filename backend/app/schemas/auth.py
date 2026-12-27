"""
auth.py (schemas)
-----------------
Purpose:
    Pydantic models validating login requests and formatting auth responses.
    Password hashes are NEVER included in any response schema.
"""

from pydantic import BaseModel, EmailStr


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserInfoResponse(BaseModel):
    id: int
    first_name: str
    last_name: str
    email: str
    role: str
    department_id: int | None
    department_name: str | None
    job_level: str | None
    is_active: bool


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserInfoResponse
