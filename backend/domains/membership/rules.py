"""
Membership business rules — validated BEFORE any DB write.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any, Dict

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from domains.membership.queries import get_active_registration


def validate_no_overlap(db: Session, member_id: int, start_date: str) -> None:
    """
    Prevent a member from having two active memberships simultaneously.
    Raises HTTP 409 if an active, non-expired registration exists.
    """
    active = get_active_registration(db, member_id)
    if active:
        end = active.get("end_date")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Member {member_id} already has an active membership "
                f"expiring on {end}. Please renew or wait until it expires."
            ),
        )


def validate_date_range(start_date: str, end_date: str) -> None:
    """End date must be strictly after start date."""
    try:
        start = date.fromisoformat(str(start_date))
        end = date.fromisoformat(str(end_date))
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid date format: {exc}",
        ) from exc

    if end <= start:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="End date must be after start date.",
        )


def compute_end_date(start_date: str, plan: Dict[str, Any]) -> str:
    """
    Derive end_date from start_date + plan_duration.
    plan_duration is expected to be in days (int).
    """
    try:
        start = date.fromisoformat(str(start_date))
    except ValueError:
        start = date.today()

    duration_days = int(plan.get("plan_duration") or 30)
    end = start + timedelta(days=duration_days)
    return end.isoformat()
