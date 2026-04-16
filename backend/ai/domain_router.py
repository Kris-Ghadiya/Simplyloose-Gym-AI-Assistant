"""
Domain Router — maps (domain, action) to the correct backend service call.

The LLM NEVER generates SQL. It only detects intent.
This router dispatches to service functions which own all data access.
"""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Dict

from fastapi import HTTPException
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

_now = datetime.now()


def route(
    db: Session,
    domain: str,
    action: str,
    params: Dict[str, Any],
    current_user: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Dispatch the detected intent to the appropriate service function.
    Returns a dict with 'type' and 'data' keys consumed by response_formatter.
    """
    handler = _DISPATCH_TABLE.get(f"{domain}::{action}")
    if handler is None:
        logger.warning("No handler for domain=%s action=%s", domain, action)
        return {"type": "unknown", "data": None}
    return handler(db, params, current_user)


# ── Membership handlers ───────────────────────────────────────────────────────
def _list_members(db, params, user):
    from domains.membership.service import list_members
    result = list_members(db, search=params.get("search", ""),
                          page=int(params.get("page", 1)))
    return {"type": "table", "title": "Members", "data": result["data"], "meta": result}


def _list_expiring(db, params, user):
    from domains.membership.service import get_expiring_memberships
    days = int(params.get("extracted_number", params.get("days", 7)))
    data = get_expiring_memberships(db, days)
    return {"type": "table", "title": f"Memberships Expiring in {days} Days",
            "data": data, "count": len(data)}


def _list_plans(db, params, user):
    from domains.membership.service import list_plans
    return {"type": "table", "title": "Membership Plans", "data": list_plans(db)}


def _create_member(db, params, user):
    return {"type": "form", "action": "create_member", "title": "Create New Member"}


def _register_membership(db, params, user):
    return {"type": "form", "action": "register_membership", "title": "Register Membership"}


def _renew_membership(db, params, user):
    return {"type": "form", "action": "renew_membership", "title": "Renew Membership"}


# ── Class handlers ────────────────────────────────────────────────────────────
def _list_classes(db, params, user):
    from domains.class_.service import list_classes
    result = list_classes(db)
    return {"type": "table", "title": "Available Classes", "data": result["data"]}


def _create_class(db, params, user):
    return {"type": "form", "action": "create_class", "title": "Create New Class"}


def _register_to_class(db, params, user):
    return {"type": "form", "action": "register_to_class", "title": "Register Member to Class"}


# ── Revenue handlers ──────────────────────────────────────────────────────────
def _monthly_revenue(db, params, user):
    from domains.revenue.routes import get_monthly_summary
    year = int(params.get("year", _now.year))
    month = int(params.get("month", _now.month))
    data = get_monthly_summary(db, year, month)
    return {"type": "summary", "title": f"Revenue — {month}/{year}", "data": data}


def _yearly_chart(db, params, user):
    from domains.revenue.routes import get_yearly_chart
    year = int(params.get("year", _now.year))
    data = get_yearly_chart(db, year)
    return {"type": "chart", "title": f"Monthly Revenue {year}", "data": data,
            "chart_type": "bar", "x_key": "month_name", "y_key": "revenue"}


def _payment_history(db, params, user):
    from domains.revenue.routes import get_payment_history
    mid = params.get("member_id") or (None if user["role"] == "admin" else user["user_id"])
    data = get_payment_history(db, mid, page=1, per_page=20)
    return {"type": "table", "title": "Payment History", "data": data["data"]}


# ── Inventory handlers ────────────────────────────────────────────────────────
def _list_inventory(db, params, user):
    from domains.inventory.routes import _list_inventory
    rows, total = _list_inventory(db, params.get("search", ""), 1, 20)
    return {"type": "table", "title": "Inventory", "data": rows, "total": total}


def _add_item(db, params, user):
    return {"type": "form", "action": "add_inventory_item", "title": "Add Inventory Item"}


# ── Employee handlers ─────────────────────────────────────────────────────────
def _list_employees(db, params, user):
    from domains.employee.routes import _list_employees
    rows, total = _list_employees(db, "", 1, 20)
    return {"type": "table", "title": "Employees", "data": rows, "total": total}


def _get_attendance(db, params, user):
    return {"type": "form", "action": "get_attendance", "title": "View Attendance Record"}


# ── Health handlers ───────────────────────────────────────────────────────────
def _get_assessments(db, params, user):
    from domains.health.routes import _get_assessments
    mid = int(params.get("extracted_number", params.get("member_id", user["user_id"])))
    data = _get_assessments(db, mid)
    return {"type": "table", "title": f"Assessments for Member {mid}", "data": data}


def _add_assessment(db, params, user):
    return {"type": "form", "action": "add_assessment", "title": "Add Body Assessment"}


def _calorie_stats(db, params, user):
    from domains.health.routes import _calorie_stats
    mid = int(params.get("extracted_number", params.get("member_id", user["user_id"])))
    days = int(params.get("days", 30))
    data = _calorie_stats(db, mid, days)
    return {"type": "summary", "title": f"Calorie Stats (Last {days} Days)", "data": data}


def _list_exercises(db, params, user):
    from domains.health.routes import _list_exercises
    return {"type": "table", "title": "Exercises", "data": _list_exercises(db)}


# ── Dispatch table ────────────────────────────────────────────────────────────
_DISPATCH_TABLE = {
    # Membership
    "membership::list_members": _list_members,
    "membership::get_member": _list_members,
    "membership::create_member": _create_member,
    "membership::register_membership": _register_membership,
    "membership::renew_membership": _renew_membership,
    "membership::list_expiring": _list_expiring,
    "membership::list_plans": _list_plans,
    # Class
    "class::list_classes": _list_classes,
    "class::get_class": _list_classes,
    "class::create_class": _create_class,
    "class::register_to_class": _register_to_class,
    # Revenue
    "revenue::monthly_revenue": _monthly_revenue,
    "revenue::yearly_chart": _yearly_chart,
    "revenue::payment_history": _payment_history,
    "revenue::category_breakdown": _monthly_revenue,
    # Inventory
    "inventory::list_inventory": _list_inventory,
    "inventory::add_item": _add_item,
    "inventory::list_suppliers": _list_inventory,
    # Employee
    "employee::list_employees": _list_employees,
    "employee::get_attendance": _get_attendance,
    "employee::mark_attendance": _get_attendance,
    # Health
    "health::get_assessments": _get_assessments,
    "health::add_assessment": _add_assessment,
    "health::calorie_stats": _calorie_stats,
    "health::list_exercises": _list_exercises,
}
