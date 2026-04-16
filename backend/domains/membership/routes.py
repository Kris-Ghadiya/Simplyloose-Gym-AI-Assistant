"""
Membership domain REST endpoints.

All write operations require Admin role.
Members can read their own data.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from auth.dependencies import get_current_user
from core.role_guard import require_roles, assert_owns_or_admin
from database import get_db
from domains.membership import service as svc

router = APIRouter()


@router.get("/members", summary="List all members (Admin)")
def list_members(
    search: str = Query("", description="Search by name, email, or phone"),
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("admin")),
):
    return svc.list_members(db, search, page, per_page)


@router.get("/members/{member_id}", summary="Get a member's profile")
def get_member(
    member_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    assert_owns_or_admin(current_user, member_id)
    return svc.get_member(db, member_id)


@router.post("/members", summary="Create a new member (Admin)", status_code=201)
def create_member(
    body: Dict[str, Any],
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("admin")),
):
    return svc.create_member(db, body, current_user)


@router.post("/register", summary="Register a membership plan (Admin)", status_code=201)
def register_membership(
    body: Dict[str, Any],
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("admin")),
):
    return svc.register_membership(db, body, current_user)


@router.put("/members/{member_id}/renew", summary="Renew a membership (Admin)")
def renew_membership(
    member_id: int,
    body: Dict[str, Any],
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("admin")),
):
    return svc.renew_membership(db, member_id, body, current_user)


@router.get("/expiring", summary="List expiring memberships (Admin)")
def expiring_memberships(
    days: int = Query(7, ge=1, le=90, description="Days until expiry threshold"),
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("admin")),
):
    return svc.get_expiring_memberships(db, days)


@router.get("/plans", summary="List all membership plans")
def list_plans(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    return svc.list_plans(db)


@router.delete("/members/{member_id}", summary="Deactivate a member (Admin — soft delete)")
def delete_member(
    member_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("admin")),
):
    return svc.delete_member(db, member_id, current_user)
