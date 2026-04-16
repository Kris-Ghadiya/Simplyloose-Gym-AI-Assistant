"""Employee domain — SQL queries + service + routes."""
from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from auth.dependencies import get_current_user
from core.role_guard import require_roles, assert_owns_or_admin
from core.transaction_manager import managed_transaction
from core.audit_logger import log_operation
from database import get_db

router = APIRouter()


# ── Queries ───────────────────────────────────────────────────────────────────
def _list_employees(db: Session, search: str, page: int, per_page: int):
    offset = (page - 1) * per_page
    q_param = f"%{search}%"
    sql = text("""
        SELECT * FROM employee_master
        WHERE (first_name LIKE :q OR last_name LIKE :q OR mobile_no LIKE :q OR designation LIKE :q)
          AND status != 0
        ORDER BY id DESC LIMIT :lim OFFSET :off
    """) if search else text("""
        SELECT * FROM employee_master WHERE status != 0
        ORDER BY id DESC LIMIT :lim OFFSET :off
    """)
    params = {"lim": per_page, "off": offset}
    if search:
        params["q"] = q_param
    rows = db.execute(sql, params).mappings().all()
    total = db.execute(text("SELECT COUNT(*) FROM employee_master WHERE status != 0")).scalar_one()
    return [dict(r) for r in rows], int(total)


def _get_attendance(db: Session, employee_id: int, month: int, year: int):
    sql = text("""
        SELECT * FROM employee_attendance
        WHERE employee_id = :eid
          AND MONTH(attendance_date) = :month
          AND YEAR(attendance_date) = :year
        ORDER BY attendance_date
    """)
    return [dict(r) for r in db.execute(sql, {"eid": employee_id, "month": month, "year": year}).mappings().all()]


def _get_salary_slip(db: Session, employee_id: int, month: int, year: int):
    sql = text("""
        SELECT * FROM employee_salary_slip
        WHERE employee_id = :eid AND salary_month = :month AND salary_year = :year
        LIMIT 1
    """)
    row = db.execute(sql, {"eid": employee_id, "month": month, "year": year}).mappings().first()
    return dict(row) if row else None


# ── Routes ────────────────────────────────────────────────────────────────────
@router.get("/", summary="List employees (Admin)")
def list_employees(
    search: str = Query(""),
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    _=Depends(require_roles("admin")),
):
    rows, total = _list_employees(db, search, page, per_page)
    return {"data": rows, "total": total, "page": page, "per_page": per_page}


@router.get("/{employee_id}/attendance", summary="Employee attendance")
def get_attendance(
    employee_id: int,
    month: int = Query(..., ge=1, le=12),
    year: int = Query(...),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    assert_owns_or_admin(current_user, employee_id)
    return _get_attendance(db, employee_id, month, year)


@router.get("/{employee_id}/salary-slip", summary="Salary slip")
def get_salary_slip(
    employee_id: int,
    month: int = Query(..., ge=1, le=12),
    year: int = Query(...),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    assert_owns_or_admin(current_user, employee_id)
    slip = _get_salary_slip(db, employee_id, month, year)
    if not slip:
        raise HTTPException(404, detail=f"No salary slip found for employee {employee_id} on {month}/{year}.")
    return slip


@router.post("/{employee_id}/attendance", summary="Mark attendance (Admin)", status_code=201)
def mark_attendance(
    employee_id: int,
    body: Dict[str, Any],
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("admin")),
):
    sql = text("""
        INSERT INTO employee_attendance
            (employee_id, attendance_date, check_in, check_out, status)
        VALUES (:employee_id, :attendance_date, :check_in, :check_out, 1)
    """)
    payload = {
        "employee_id": employee_id,
        "attendance_date": body.get("attendance_date"),
        "check_in": body.get("check_in"),
        "check_out": body.get("check_out"),
    }
    with managed_transaction(db):
        new_id = db.execute(sql, payload).lastrowid
        log_operation(db, current_user["user_id"], current_user["role"],
                      "CREATE", "employee_attendance", new_id, after=payload)
    return {"message": "Attendance marked.", "id": new_id}
