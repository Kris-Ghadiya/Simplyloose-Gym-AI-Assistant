"""
Authentication service — user lookup and password verification.

The table and column names are configurable via settings so this works
with any existing schema (employee_master, users, members, etc.)
"""
from __future__ import annotations

import logging
from typing import Any, Dict

from passlib.context import CryptContext
from sqlalchemy import text
from sqlalchemy.orm import Session

from config import settings

logger = logging.getLogger(__name__)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Compare a plaintext password against a bcrypt hash."""
    try:
        return pwd_context.verify(plain_password, hashed_password)
    except Exception:
        # Fallback for legacy plain-text passwords stored in old systems
        return plain_password == hashed_password


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def authenticate_user(db: Session, username: str, password: str) -> Dict[str, Any] | None:
    """
    Look up the user by username in the configured auth table.
    Returns the user row dict on success, None on failure.
    Normalises role to lowercase; defaults to 'member' if the column is missing.
    """
    table = settings.auth_table
    username_col = settings.auth_username_column
    password_col = settings.auth_password_column
    role_col = settings.auth_role_column
    id_col = settings.auth_id_column

    sql = text(
        f"SELECT {id_col}, {username_col}, {password_col}, {role_col} "  # noqa: S608
        f"FROM {table} WHERE {username_col} = :username AND status != 0 LIMIT 1"
    )

    try:
        row = db.execute(sql, {"username": username}).mappings().first()
    except Exception:
        # Fallback: table might not have a status column
        sql_fallback = text(
            f"SELECT {id_col}, {username_col}, {password_col}, {role_col} "
            f"FROM {table} WHERE {username_col} = :username LIMIT 1"
        )
        row = db.execute(sql_fallback, {"username": username}).mappings().first()

    if row is None:
        logger.debug("authenticate_user: no user found for username=%s", username)
        return None

    row_dict = dict(row)
    stored_password = row_dict.get(password_col, "")

    if not verify_password(password, stored_password):
        logger.debug("authenticate_user: password mismatch for username=%s", username)
        return None

    raw_role = str(row_dict.get(role_col, "member")).lower().strip()
    # Normalise roles to our three canonical values
    if raw_role in {"admin", "administrator", "superadmin", "super_admin"}:
        role = "admin"
    elif raw_role in {"member", "customer", "client"}:
        role = "member"
    else:
        role = "guest"

    return {
        "user_id": row_dict[id_col],
        "username": row_dict[username_col],
        "role": role,
    }


def get_user_by_id(db: Session, user_id: int) -> Dict[str, Any] | None:
    """Fetch a user record by primary key from the auth table."""
    table = settings.auth_table
    id_col = settings.auth_id_column
    username_col = settings.auth_username_column
    role_col = settings.auth_role_column

    sql = text(
        f"SELECT {id_col}, {username_col}, {role_col} "
        f"FROM {table} WHERE {id_col} = :uid LIMIT 1"
    )
    row = db.execute(sql, {"uid": user_id}).mappings().first()
    return dict(row) if row else None
