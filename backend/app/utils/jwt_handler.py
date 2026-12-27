"""
jwt_handler.py
--------------
Purpose:
    Creates and verifies JSON Web Tokens (JWT) used to authenticate logged-in
    users across API requests.
"""

from datetime import datetime, timedelta, timezone
import jwt

from app.config import settings


def create_access_token(user_id: int, role: str) -> str:
    """Generate a signed JWT containing the user's ID, role, and expiry time."""
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=settings.jwt_expire_minutes)
    payload = {
        "sub": str(user_id),
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    return jwt.encode(
        payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm
    )


def decode_access_token(token: str) -> dict:
    """
    Verify token signature and expiration, returning its payload.
    Raises jwt.PyJWTError if the token is invalid or expired.
    """
    return jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
    )
