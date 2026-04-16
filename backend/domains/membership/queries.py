"""
Membership domain — raw SQL queries.
All queries use SQLAlchemy `text()` — no ORM models needed since we cannot
modify the existing schema.
"""
from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.orm import Session


def get_member_by_id(db: Session, member_id: int):
    sql = text("SELECT * FROM membership_master WHERE id = :id LIMIT 1")
    return db.execute(sql, {"id": member_id}).mappings().first()


def list_members(db: Session, search: str = "", page: int = 1, per_page: int = 20):
    offset = (page - 1) * per_page
    if search:
        sql = text("""
            SELECT * FROM membership_master
            WHERE (first_name LIKE :q OR last_name LIKE :q OR email LIKE :q OR mobile_no LIKE :q)
              AND status != 0
            ORDER BY id DESC LIMIT :lim OFFSET :off
        """)
        rows = db.execute(sql, {"q": f"%{search}%", "lim": per_page, "off": offset}).mappings().all()
        count_sql = text("""
            SELECT COUNT(*) FROM membership_master
            WHERE (first_name LIKE :q OR last_name LIKE :q OR email LIKE :q OR mobile_no LIKE :q)
              AND status != 0
        """)
        total = db.execute(count_sql, {"q": f"%{search}%"}).scalar_one()
    else:
        sql = text("""
            SELECT * FROM membership_master WHERE status != 0
            ORDER BY id DESC LIMIT :lim OFFSET :off
        """)
        rows = db.execute(sql, {"lim": per_page, "off": offset}).mappings().all()
        total = db.execute(text("SELECT COUNT(*) FROM membership_master WHERE status != 0")).scalar_one()

    return [dict(r) for r in rows], int(total)


def get_member_registrations(db: Session, member_id: int):
    sql = text("""
        SELECT mr.*, pm.plan_name, pm.plan_duration, pm.plan_amount
        FROM membership_registration mr
        LEFT JOIN plan_master pm ON mr.plan_id = pm.id
        WHERE mr.member_id = :mid
        ORDER BY mr.start_date DESC
    """)
    return [dict(r) for r in db.execute(sql, {"mid": member_id}).mappings().all()]


def get_active_registration(db: Session, member_id: int):
    sql = text("""
        SELECT mr.*, pm.plan_name
        FROM membership_registration mr
        LEFT JOIN plan_master pm ON mr.plan_id = pm.id
        WHERE mr.member_id = :mid
          AND mr.status = 1
          AND mr.end_date >= CURDATE()
        ORDER BY mr.end_date DESC
        LIMIT 1
    """)
    row = db.execute(sql, {"mid": member_id}).mappings().first()
    return dict(row) if row else None


def get_expiring_memberships(db: Session, days: int = 7):
    sql = text("""
        SELECT mr.*, mm.first_name, mm.last_name, mm.email, mm.mobile_no,
               pm.plan_name, mr.end_date,
               DATEDIFF(mr.end_date, CURDATE()) AS days_left
        FROM membership_registration mr
        JOIN membership_master mm ON mr.member_id = mm.id
        LEFT JOIN plan_master pm ON mr.plan_id = pm.id
        WHERE mr.status = 1
          AND mr.end_date BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL :days DAY)
        ORDER BY mr.end_date ASC
    """)
    return [dict(r) for r in db.execute(sql, {"days": days}).mappings().all()]


def list_plans(db: Session):
    sql = text("SELECT * FROM plan_master WHERE status != 0 ORDER BY plan_amount ASC")
    return [dict(r) for r in db.execute(sql).mappings().all()]


def create_member(db: Session, data: dict) -> int:
    sql = text("""
        INSERT INTO membership_master
            (first_name, last_name, email, mobile_no, date_of_birth, gender,
             address, city, state, pincode, join_date, status)
        VALUES
            (:first_name, :last_name, :email, :mobile_no, :date_of_birth, :gender,
             :address, :city, :state, :pincode, COALESCE(:join_date, CURDATE()), 1)
    """)
    result = db.execute(sql, data)
    return result.lastrowid


def create_registration(db: Session, data: dict) -> int:
    sql = text("""
        INSERT INTO membership_registration
            (member_id, plan_id, start_date, end_date, amount_paid, payment_mode, status)
        VALUES
            (:member_id, :plan_id, :start_date, :end_date, :amount_paid, :payment_mode, 1)
    """)
    result = db.execute(sql, data)
    return result.lastrowid


def renew_registration(db: Session, registration_id: int, new_end_date: str, amount_paid: float) -> None:
    sql = text("""
        UPDATE membership_registration
        SET end_date = :end_date, amount_paid = :amount_paid, status = 1
        WHERE id = :id
    """)
    db.execute(sql, {"end_date": new_end_date, "amount_paid": amount_paid, "id": registration_id})


def soft_delete_member(db: Session, member_id: int) -> None:
    db.execute(text("UPDATE membership_master SET status = 0 WHERE id = :id"), {"id": member_id})
