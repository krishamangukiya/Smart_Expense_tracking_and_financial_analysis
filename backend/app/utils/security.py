"""
security.py
-----------
Purpose:
    Password hashing and verification helpers using bcrypt.
    Passwords are NEVER stored in plaintext in PostgreSQL.
"""

import bcrypt


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password with a random bcrypt salt."""
    password_bytes = plain_password.encode("utf-8")
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password_bytes, salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Check a plaintext password against a stored bcrypt hash."""
    return bcrypt.checkpw(
        plain_password.encode("utf-8"),
        password_hash.encode("utf-8"),
    )
