"""
Membership service layer — orchestrates validation, rules, queries, and audit logging.
"""
from __future__ import annotations

import logging
from datetime import date
from typing import Any, Dict, List, Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from core.validator import validator
from core.transaction_manager import managed_transaction
from core.audit_logger import log_operation
from domains.membership import queries as q
from domains.membership.rules import (
    validate_no_overlap,
    validate_date_range,
    compute_end_date,
)

logger = logging.getLogger(__name__)


def list_members(
    db: Session, search: str = "", page: int = 1, per_page: int = 20
) -> Dict[str, Any]:
    rows, total = q.list_members(db, search, page, per_page)
    return {
        "data": rows,
        "total": total,
        "page": page,
        "per_page": per_page,
        "pages": (total + per_page - 1) // per_page,
    }


def get_member(db: Session, member_id: int) -> Dict[str, Any]:
    member = q.get_member_by_id(db, member_id)
    if not member:
        raise HTTPException(status_code=404, detail=f"Member {member_id} not found.")
    registrations = q.get_member_registrations(db, member_id)
    return {**dict(member), "registrations": registrations}


def create_member(
    db: Session,
    data: Dict[str, Any],
    current_user: Dict[str, Any],
) -> Dict[str, Any]:
    result = validator.validate_all(
        db, "membership_master", data, operation="create",
        unique_checks=[
            {"col": "email", "value": data.get("email")},
            {"col": "mobile_no", "value": data.get("mobile_no")},
        ],
    )
    if not result.ok:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=result.errors,
        )

    with managed_transaction(db):
        new_id = q.create_member(db, data)
        log_operation(
            db, current_user["user_id"], current_user["role"],
            "CREATE", "membership_master", new_id, after=data,
        )

    return {"message": "Member created successfully.", "member_id": new_id}


def register_membership(
    db: Session,
    data: Dict[str, Any],
    current_user: Dict[str, Any],
) -> Dict[str, Any]:
    member_id = int(data["member_id"])
    plan_id = int(data["plan_id"])

    # Rule: no overlapping active membership
    validate_no_overlap(db, member_id, data.get("start_date", date.today().isoformat()))

    # Fetch plan to compute end_date if not provided
    plans = {p["id"]: p for p in q.list_plans(db)}
    if plan_id not in plans:
        raise HTTPException(404, detail=f"Plan {plan_id} not found.")
    plan = plans[plan_id]

    start_date = data.get("start_date") or date.today().isoformat()
    end_date = data.get("end_date") or compute_end_date(start_date, plan)
    validate_date_range(start_date, end_date)

    payload = {
        "member_id": member_id,
        "plan_id": plan_id,
        "start_date": start_date,
        "end_date": end_date,
        "amount_paid": data.get("amount_paid", plan.get("plan_amount", 0)),
        "payment_mode": data.get("payment_mode", "cash"),
    }

    result = validator.validate_all(db, "membership_registration", payload, operation="create",
        fk_checks=[
            {"ref_table": "membership_master", "ref_col": "id", "value": member_id, "field_label": "member_id"},
            {"ref_table": "plan_master", "ref_col": "id", "value": plan_id, "field_label": "plan_id"},
        ],
    )
    if not result.ok:
        raise HTTPException(422, detail=result.errors)

    with managed_transaction(db):
        reg_id = q.create_registration(db, payload)
        log_operation(db, current_user["user_id"], current_user["role"],
                      "CREATE", "membership_registration", reg_id, after=payload)

    return {
        "message": "Membership registered successfully.",
        "registration_id": reg_id,
        "start_date": start_date,
        "end_date": end_date,
        "plan": plan.get("plan_name"),
    }


def renew_membership(
    db: Session,
    member_id: int,
    data: Dict[str, Any],
    current_user: Dict[str, Any],
) -> Dict[str, Any]:
    active = q.get_active_registration(db, member_id)
    if not active:
        raise HTTPException(404, detail=f"No active membership found for member {member_id}.")

    plan_list = q.list_plans(db)
    plan = next((p for p in plan_list if p["id"] == active["plan_id"]), None) or {}
    new_end = compute_end_date(active["end_date"], plan)
    amount = data.get("amount_paid", active.get("amount_paid", 0))

    with managed_transaction(db):
        q.renew_registration(db, active["id"], new_end, amount)
        log_operation(db, current_user["user_id"], current_user["role"],
                      "UPDATE", "membership_registration", active["id"],
                      before=active, after={"end_date": new_end, "amount_paid": amount})

    return {"message": "Membership renewed.", "new_end_date": new_end}


def get_expiring_memberships(db: Session, days: int = 7) -> List[Dict[str, Any]]:
    return q.get_expiring_memberships(db, days)


def list_plans(db: Session) -> List[Dict[str, Any]]:
    return q.list_plans(db)


def delete_member(
    db: Session, member_id: int, current_user: Dict[str, Any]
) -> Dict[str, Any]:
    member = q.get_member_by_id(db, member_id)
    if not member:
        raise HTTPException(404, detail=f"Member {member_id} not found.")

    with managed_transaction(db):
        q.soft_delete_member(db, member_id)
        log_operation(db, current_user["user_id"], current_user["role"],
                      "SOFT_DELETE", "membership_master", member_id, before=dict(member))

    return {"message": f"Member {member_id} deactivated (soft delete)."}
