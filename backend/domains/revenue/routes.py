"""Revenue domain service and routes."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from auth.dependencies import get_current_user
from core.role_guard import require_roles, assert_owns_or_admin
from database import get_db
from domains.revenue import queries as q

router = APIRouter()


# ── Service ───────────────────────────────────────────────────────────────────
def get_monthly_summary(db: Session, year: int, month: int) -> Dict[str, Any]:
    data = q.monthly_revenue(db, year, month)
    return {"year": year, "month": month, **data}


def get_yearly_chart(db: Session, year: int):
    return q.revenue_by_month(db, year)


def get_payment_history(db: Session, member_id: Optional[int], page: int, per_page: int) -> Dict[str, Any]:
    rows, total = q.payment_history(db, member_id, page, per_page)
    return {"data": rows, "total": total, "page": page, "per_page": per_page}


def get_category_breakdown(db: Session, year: int, month: Optional[int]):
    return q.revenue_by_category(db, year, month)


# ── Routes ────────────────────────────────────────────────────────────────────
now = datetime.now()


@router.get("/monthly", summary="Monthly revenue summary (Admin)")
def monthly_revenue(
    year: int = Query(now.year),
    month: int = Query(now.month, ge=1, le=12),
    db: Session = Depends(get_db),
    _=Depends(require_roles("admin")),
):
    return get_monthly_summary(db, year, month)


@router.get("/yearly-chart", summary="Revenue chart by month for a year (Admin)")
def yearly_chart(
    year: int = Query(now.year),
    db: Session = Depends(get_db),
    _=Depends(require_roles("admin")),
):
    return get_yearly_chart(db, year)


@router.get("/payments", summary="Payment history (Admin or own member)")
def payment_history(
    member_id: Optional[int] = Query(None),
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    if member_id:
        assert_owns_or_admin(current_user, member_id)
    elif current_user["role"] != "admin":
        member_id = current_user["user_id"]
    return get_payment_history(db, member_id, page, per_page)


@router.get("/by-category", summary="Revenue breakdown by category (Admin)")
def category_breakdown(
    year: int = Query(now.year),
    month: Optional[int] = Query(None, ge=1, le=12),
    db: Session = Depends(get_db),
    _=Depends(require_roles("admin")),
):
    return get_category_breakdown(db, year, month)
