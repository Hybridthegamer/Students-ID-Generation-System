"""Authentication helpers using bcrypt."""
from __future__ import annotations

import bcrypt
from database.models import (
    create_user, get_user_by_username, update_last_login, write_audit_log
)


def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()


def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode(), hashed.encode())


def login(username: str, password: str):
    """Return user row on success, None on failure."""
    user = get_user_by_username(username)
    if not user:
        return None
    if not verify_password(password, user["password_hash"]):
        return None
    update_last_login(user["id"])
    write_audit_log(user["id"], "LOGIN", details=f"User '{username}' logged in")
    return user


def create_default_admin() -> None:
    """Seed the initial admin account if no users exist."""
    from database.db_manager import get_connection
    with get_connection() as conn:
        count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if count == 0:
        create_user(
            username="admin",
            password_hash=hash_password("Admin@1234"),
            full_name="System Administrator",
            role="admin",
            email="admin@institution.edu.ng",
        )
