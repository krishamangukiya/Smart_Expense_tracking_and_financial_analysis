"""
auth.py (router)
----------------
Purpose:
    Authentication endpoints:
      - POST /auth/login  : Verify email/password and return JWT + user profile
      - GET  /auth/me     : Return the currently authenticated user's profile
      - GET  /auth/check/{role} : Simple backend RBAC verification endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.database.connection import get_db
from app.middleware.auth import get_current_user, require_roles
from app.models import User
from app.schemas.auth import LoginRequest, TokenResponse, UserInfoResponse
from app.utils.jwt_handler import create_access_token
from app.utils.security import verify_password


router = APIRouter(prefix="/auth", tags=["Auth"])


def serialize_user(user: User) -> UserInfoResponse:
    """Convert a SQLAlchemy User ORM object into a safe API response schema."""
    return UserInfoResponse(
        id=user.id,
        first_name=user.first_name,
        last_name=user.last_name,
        email=user.email,
        role=user.role.name,
        department_id=user.department_id,
        department_name=user.department.name if user.department else None,
        job_level=user.job_level,
        is_active=user.is_active,
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """Authenticate a user by email and password and issue a Bearer JWT."""
    normalized_email = payload.email.strip().lower()
    user = (
        db.query(User)
        .options(joinedload(User.role), joinedload(User.department))
        .filter(User.email == normalized_email)
        .first()
    )

    # Return the same generic error whether the email or password is wrong
    # so attackers cannot guess valid email addresses.
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This user account is inactive.",
        )

    token = create_access_token(user_id=user.id, role=user.role.name)
    return TokenResponse(access_token=token, user=serialize_user(user))


@router.get("/me", response_model=UserInfoResponse)
def get_me(current_user: User = Depends(get_current_user)) -> UserInfoResponse:
    """Return profile details for the currently signed-in user."""
    return serialize_user(current_user)


@router.get("/check/admin")
def check_admin_access(
    current_user: User = Depends(require_roles("admin")),
) -> dict[str, str]:
    """Role-guard check endpoint accessible only by Admin."""
    return {"access": "granted", "role": current_user.role.name}


@router.get("/check/manager")
def check_manager_access(
    current_user: User = Depends(require_roles("manager")),
) -> dict[str, str]:
    """Role-guard check endpoint accessible only by Department Manager."""
    return {"access": "granted", "role": current_user.role.name}


@router.get("/check/employee")
def check_employee_access(
    current_user: User = Depends(require_roles("employee")),
) -> dict[str, str]:
    """Role-guard check endpoint accessible only by Employee."""
    return {"access": "granted", "role": current_user.role.name}
