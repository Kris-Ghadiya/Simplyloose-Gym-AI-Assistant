"""Class domain — SQL queries."""
from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.orm import Session


def list_classes(db: Session, page: int = 1, per_page: int = 20):
    offset = (page - 1) * per_page
    sql = text("""
        SELECT cm.*, cc.category_name,
               COUNT(mc.id) AS registered_count
        FROM class_master cm
        LEFT JOIN class_category cc ON cm.category_id = cc.id
        LEFT JOIN membership_class_register_master mc
               ON mc.class_id = cm.id AND mc.status = 1
        WHERE cm.status != 0
        GROUP BY cm.id
        ORDER BY cm.class_name ASC
        LIMIT :lim OFFSET :off
    """)
    rows = db.execute(sql, {"lim": per_page, "off": offset}).mappings().all()
    total = db.execute(text("SELECT COUNT(*) FROM class_master WHERE status != 0")).scalar_one()
    return [dict(r) for r in rows], int(total)


def get_class_by_id(db: Session, class_id: int):
    sql = text("""
        SELECT cm.*, cc.category_name,
               COUNT(mc.id) AS registered_count
        FROM class_master cm
        LEFT JOIN class_category cc ON cm.category_id = cc.id
        LEFT JOIN membership_class_register_master mc
               ON mc.class_id = cm.id AND mc.status = 1
        WHERE cm.id = :cid
        GROUP BY cm.id
        LIMIT 1
    """)
    row = db.execute(sql, {"cid": class_id}).mappings().first()
    return dict(row) if row else None


def get_class_registrations(db: Session, class_id: int):
    sql = text("""
        SELECT mcr.*, mm.first_name, mm.last_name, mm.mobile_no
        FROM membership_class_register_master mcr
        JOIN membership_master mm ON mcr.member_id = mm.id
        WHERE mcr.class_id = :cid AND mcr.status = 1
        ORDER BY mcr.id DESC
    """)
    return [dict(r) for r in db.execute(sql, {"cid": class_id}).mappings().all()]


def is_member_registered(db: Session, class_id: int, member_id: int) -> bool:
    sql = text("""
        SELECT COUNT(*) FROM membership_class_register_master
        WHERE class_id = :cid AND member_id = :mid AND status = 1
    """)
    return int(db.execute(sql, {"cid": class_id, "mid": member_id}).scalar_one()) > 0


def create_class(db: Session, data: dict) -> int:
    sql = text("""
        INSERT INTO class_master
            (class_name, category_id, instructor_name, schedule_day,
             schedule_time, duration_minutes, max_capacity, status)
        VALUES
            (:class_name, :category_id, :instructor_name, :schedule_day,
             :schedule_time, :duration_minutes, :max_capacity, 1)
    """)
    return db.execute(sql, data).lastrowid


def register_member_to_class(db: Session, class_id: int, member_id: int) -> int:
    sql = text("""
        INSERT INTO membership_class_register_master
            (class_id, member_id, registration_date, status)
        VALUES (:class_id, :member_id, CURDATE(), 1)
    """)
    return db.execute(sql, {"class_id": class_id, "member_id": member_id}).lastrowid


def unregister_member(db: Session, class_id: int, member_id: int) -> None:
    sql = text("""
        UPDATE membership_class_register_master
        SET status = 0 WHERE class_id = :cid AND member_id = :mid
    """)
    db.execute(sql, {"cid": class_id, "mid": member_id})


def list_categories(db: Session):
    return [dict(r) for r in db.execute(text("SELECT * FROM class_category WHERE status != 0")).mappings().all()]
