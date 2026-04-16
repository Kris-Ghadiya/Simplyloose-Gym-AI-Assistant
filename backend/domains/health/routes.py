"""Health domain — SQL queries + service + routes."""
from __future__ import annotations

from typing import Any, Dict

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
def _get_assessments(db: Session, member_id: int):
    sql = text("""
        SELECT * FROM body_assessment
        WHERE member_id = :mid
        ORDER BY assessment_date DESC
    """)
    return [dict(r) for r in db.execute(sql, {"mid": member_id}).mappings().all()]


def _add_assessment(db: Session, data: dict) -> int:
    sql = text("""
        INSERT INTO body_assessment
            (member_id, assessment_date, weight, height, bmi, body_fat_percent,
             muscle_mass, notes, status)
        VALUES
            (:member_id, COALESCE(:assessment_date, CURDATE()), :weight, :height,
             :bmi, :body_fat_percent, :muscle_mass, :notes, 1)
    """)
    return db.execute(sql, data).lastrowid


def _calorie_stats(db: Session, member_id: int, days: int = 30):
    sql = text("""
        SELECT
            SUM(calories_burned) AS total_calories,
            AVG(calories_burned) AS avg_daily_calories,
            COUNT(*) AS workout_days
        FROM daily_calorie_burn
        WHERE member_id = :mid
          AND burn_date >= DATE_SUB(CURDATE(), INTERVAL :days DAY)
    """)
    row = db.execute(sql, {"mid": member_id, "days": days}).mappings().first()
    return dict(row) if row else {}


def _list_exercises(db: Session):
    rows = db.execute(text("SELECT * FROM exercise_master WHERE status != 0 ORDER BY exercise_name")).mappings().all()
    return [dict(r) for r in rows]


# ── Routes ────────────────────────────────────────────────────────────────────
@router.get("/assessments/{member_id}", summary="Get member body assessments")
def get_assessments(
    member_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    assert_owns_or_admin(current_user, member_id)
    return _get_assessments(db, member_id)


@router.post("/assessments", summary="Add body assessment (Admin)", status_code=201)
def add_assessment(
    body: Dict[str, Any],
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("admin")),
):
    with managed_transaction(db):
        new_id = _add_assessment(db, body)
        log_operation(db, current_user["user_id"], current_user["role"],
                      "CREATE", "body_assessment", new_id, after=body)
    return {"message": "Assessment added.", "id": new_id}


@router.delete("/assessments/{assessment_id}", summary="Remove assessment (Admin — soft delete)")
def remove_assessment(
    assessment_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("admin")),
):
    with managed_transaction(db):
        db.execute(
            text("UPDATE body_assessment SET status = 0 WHERE id = :id"),
            {"id": assessment_id},
        )
        log_operation(db, current_user["user_id"], current_user["role"],
                      "SOFT_DELETE", "body_assessment", assessment_id)
    return {"message": f"Assessment {assessment_id} removed (soft delete)."}


@router.get("/calories/{member_id}", summary="Calorie burn stats for member")
def calorie_stats(
    member_id: int,
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    assert_owns_or_admin(current_user, member_id)
    return _calorie_stats(db, member_id, days)


@router.get("/exercises", summary="List all exercises")
def list_exercises(db: Session = Depends(get_db), _=Depends(get_current_user)):
    return _list_exercises(db)
