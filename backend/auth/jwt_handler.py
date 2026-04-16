"""
JWT token creation and verification.

Token payload structure:
  {
    "user_id": int,
    "role": str,          # "admin" | "member" | "guest"
    "exp": int            # UNIX timestamp
  }
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict

from jose import JWTError, jwt
from fastapi import HTTPException, status

from config import settings

logger = logging.getLogger(__name__)

CREDENTIALS_EXCEPTION = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Could not validate credentials",
    headers={"WWW-Authenticate": "Bearer"},
)


def create_access_token(user_id: int, role: str, extra: Dict[str, Any] | None = None) -> str:
    """Return a signed JWT access token."""
    now = datetime.now(tz=timezone.utc)
    expire = now + timedelta(minutes=settings.access_token_expire_minutes)
    payload: Dict[str, Any] = {
        "user_id": user_id,
        "role": role,
        "exp": expire,
        "iat": now,
    }
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def decode_token(token: str) -> Dict[str, Any]:
    """Decode and verify the JWT.  Raises HTTP 401 on any failure."""
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm],
        )
        user_id: int | None = payload.get("user_id")
        role: str | None = payload.get("role")
        if user_id is None or role is None:
            raise CREDENTIALS_EXCEPTION
        return payload
    except JWTError as exc:
        logger.debug("JWT decode error: %s", exc)
        raise CREDENTIALS_EXCEPTION from exc
