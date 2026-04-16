"""
FastAPI dependencies for authentication.

Usage in routes:
    @router.get("/protected")
    def protected(current_user: dict = Depends(get_current_user)):
        ...
"""
from __future__ import annotations

from typing import Dict, Any

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from auth.jwt_handler import decode_token

bearer_scheme = HTTPBearer(auto_error=True)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> Dict[str, Any]:
    """Extract and validate the Bearer token from the Authorization header."""
    return decode_token(credentials.credentials)


def get_optional_user(
    credentials: HTTPAuthorizationCredentials = Depends(
        HTTPBearer(auto_error=False)
    ),
) -> Dict[str, Any] | None:
    """Return the user payload if a valid token is present, else None (guest)."""
    if credentials is None:
        return None
    try:
        return decode_token(credentials.credentials)
    except HTTPException:
        return None
