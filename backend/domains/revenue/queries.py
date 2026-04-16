"""Revenue domain — SQL queries."""
from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.orm import Session


def monthly_revenue(db: Session, year: int, month: int):
    sql = text("""
        SELECT
            COALESCE(SUM(pd.amount), 0) AS total_revenue,
            COUNT(DISTINCT pm.id)        AS total_transactions,
            COUNT(DISTINCT pm.member_id) AS unique_members
        FROM pos_master pm
        JOIN pos_detail pd ON pd.pos_id = pm.id
        WHERE YEAR(pm.sale_date) = :year AND MONTH(pm.sale_date) = :month
          AND pm.status != 0
    """)
    row = db.execute(sql, {"year": year, "month": month}).mappings().first()
    return dict(row) if row else {}


def revenue_by_month(db: Session, year: int):
    sql = text("""
        SELECT
            MONTH(pm.sale_date)          AS month,
            MONTHNAME(pm.sale_date)      AS month_name,
            COALESCE(SUM(pd.amount), 0)  AS revenue,
            COUNT(DISTINCT pm.id)         AS transactions
        FROM pos_master pm
        JOIN pos_detail pd ON pd.pos_id = pm.id
        WHERE YEAR(pm.sale_date) = :year AND pm.status != 0
        GROUP BY MONTH(pm.sale_date), MONTHNAME(pm.sale_date)
        ORDER BY month ASC
    """)
    return [dict(r) for r in db.execute(sql, {"year": year}).mappings().all()]


def payment_history(db: Session, member_id: int | None, page: int, per_page: int):
    offset = (page - 1) * per_page
    if member_id:
        sql = text("""
            SELECT pm.*, pp.payment_mode, pp.payment_status, pp.amount AS paid_amount
            FROM pos_master pm
            LEFT JOIN pos_payment pp ON pp.pos_id = pm.id
            WHERE pm.member_id = :mid AND pm.status != 0
            ORDER BY pm.sale_date DESC LIMIT :lim OFFSET :off
        """)
        rows = db.execute(sql, {"mid": member_id, "lim": per_page, "off": offset}).mappings().all()
        total_sql = text("SELECT COUNT(*) FROM pos_master WHERE member_id = :mid AND status != 0")
        total = db.execute(total_sql, {"mid": member_id}).scalar_one()
    else:
        sql = text("""
            SELECT pm.*, pp.payment_mode, pp.payment_status, pp.amount AS paid_amount
            FROM pos_master pm
            LEFT JOIN pos_payment pp ON pp.pos_id = pm.id
            WHERE pm.status != 0
            ORDER BY pm.sale_date DESC LIMIT :lim OFFSET :off
        """)
        rows = db.execute(sql, {"lim": per_page, "off": offset}).mappings().all()
        total = db.execute(text("SELECT COUNT(*) FROM pos_master WHERE status != 0")).scalar_one()

    return [dict(r) for r in rows], int(total)


def revenue_by_category(db: Session, year: int, month: int | None = None):
    where = "YEAR(pm.sale_date) = :year"
    params: dict = {"year": year}
    if month:
        where += " AND MONTH(pm.sale_date) = :month"
        params["month"] = month
    sql = text(f"""
        SELECT pd.item_category AS category,
               SUM(pd.amount) AS revenue,
               COUNT(*) AS transactions
        FROM pos_detail pd
        JOIN pos_master pm ON pd.pos_id = pm.id
        WHERE {where} AND pm.status != 0
        GROUP BY pd.item_category
        ORDER BY revenue DESC
    """)
    return [dict(r) for r in db.execute(sql, params).mappings().all()]
