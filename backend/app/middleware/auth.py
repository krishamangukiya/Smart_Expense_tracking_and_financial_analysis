"""
auth.py (middleware / dependencies)
-----------------------------------
Purpose:
    FastAPI dependencies that enforce authentication (JWT) and role-based
    access control (RBAC) strictly on the backend.

Usage in routers:
    @router.get("/admin-only")
    def admin_route(user: User = Depends(require_roles("admin"))):
        ...
"""

from collections.abc import Callable
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from sqlalchemy.orm import Session, joinedload

from app.database.connection import get_db
from app.models import User
from app.utils.jwt_handler import decode_access_token


# auto_error=False lets us return a clear, consistent 401 message.
bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Validate Bearer JWT and return the active User record from PostgreSQL."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Provide a Bearer token.",
        )

    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload.get("sub", ""))
    except (jwt.PyJWTError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token.",
        )

    user = (
        db.query(User)
        .options(joinedload(User.role), joinedload(User.department))
        .filter(User.id == user_id)
        .first()
    )
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found or inactive.",
        )
    return user


def require_roles(*allowed_roles: str) -> Callable:
    """Return a dependency allowing only users whose DB role is in allowed_roles."""
    allowed = {r.lower() for r in allowed_roles}

    def _role_checker(current_user: User = Depends(get_current_user)) -> User:
        user_role = current_user.role.name.lower() if current_user.role else ""
        if user_role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required role: {', '.join(sorted(allowed))}.",
            )
        return current_user

    return _role_checker
