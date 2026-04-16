"""
Role-based access control dependency factory.

Usage:
    @router.post("/create")
    def create(current_user=Depends(require_roles("admin"))):
        ...

    @router.get("/report")
    def report(current_user=Depends(require_roles("admin", "member"))):
        ...
"""
from __future__ import annotations

from typing import Any, Dict

from fastapi import Depends, HTTPException, status

from auth.dependencies import get_current_user

VALID_ROLES = {"admin", "member", "guest"}


def require_roles(*allowed_roles: str):
    """
    FastAPI dependency factory.
    Returns a dependency that raises HTTP 403 if the authenticated user's role
    is not in *allowed_roles*.
    """
    allowed = {r.lower() for r in allowed_roles}
    if not allowed.issubset(VALID_ROLES):
        raise ValueError(f"Invalid roles specified: {allowed - VALID_ROLES}")

    def dependency(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
        user_role = (current_user.get("role") or "guest").lower()
        if user_role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required role(s): {sorted(allowed)}. Your role: {user_role}",
            )
        return current_user

    return dependency


def require_self_or_admin(resource_user_id_param: str = "user_id"):
    """
    Dependency that allows access if the authenticated user is an admin
    OR if they are accessing their own resource.
    """
    def dependency(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
        return current_user  # actual check done in route using this
    return dependency


def is_admin(current_user: Dict[str, Any]) -> bool:
    return (current_user.get("role") or "").lower() == "admin"


def is_member(current_user: Dict[str, Any]) -> bool:
    return (current_user.get("role") or "").lower() == "member"


def assert_owns_or_admin(current_user: Dict[str, Any], resource_user_id: int) -> None:
    """Raise 403 if the user does not own the resource and is not an admin."""
    if not is_admin(current_user) and current_user.get("user_id") != resource_user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this resource.",
        )
