"""Inventory domain — SQL queries + service + routes (combined for brevity)."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from auth.dependencies import get_current_user
from core.role_guard import require_roles
from core.validator import validator
from core.transaction_manager import managed_transaction
from core.audit_logger import log_operation
from database import get_db

router = APIRouter()


# ── Queries ───────────────────────────────────────────────────────────────────
def _list_inventory(db: Session, search: str, page: int, per_page: int):
    offset = (page - 1) * per_page
    if search:
        sql = text("""
            SELECT i.*, ib.brand_name, ic.category_name, is2.supplier_name
            FROM inventory i
            LEFT JOIN inventory_brand ib ON i.brand_id = ib.id
            LEFT JOIN inventory_category ic ON i.category_id = ic.id
            LEFT JOIN inventory_supplier is2 ON i.supplier_id = is2.id
            WHERE (i.item_name LIKE :q OR ib.brand_name LIKE :q OR ic.category_name LIKE :q)
              AND i.status != 0
            ORDER BY i.item_name LIMIT :lim OFFSET :off
        """)
        rows = db.execute(sql, {"q": f"%{search}%", "lim": per_page, "off": offset}).mappings().all()
        total = db.execute(text("SELECT COUNT(*) FROM inventory WHERE status != 0")).scalar_one()
    else:
        sql = text("""
            SELECT i.*, ib.brand_name, ic.category_name, is2.supplier_name
            FROM inventory i
            LEFT JOIN inventory_brand ib ON i.brand_id = ib.id
            LEFT JOIN inventory_category ic ON i.category_id = ic.id
            LEFT JOIN inventory_supplier is2 ON i.supplier_id = is2.id
            WHERE i.status != 0 ORDER BY i.item_name LIMIT :lim OFFSET :off
        """)
        rows = db.execute(sql, {"lim": per_page, "off": offset}).mappings().all()
        total = db.execute(text("SELECT COUNT(*) FROM inventory WHERE status != 0")).scalar_one()
    return [dict(r) for r in rows], int(total)


def _update_stock(db: Session, item_id: int, quantity_change: int, reason: str) -> None:
    """Add or subtract stock with a floor of 0."""
    current = db.execute(
        text("SELECT quantity FROM inventory WHERE id = :id"), {"id": item_id}
    ).scalar_one_or_none()
    if current is None:
        raise HTTPException(404, detail=f"Inventory item {item_id} not found.")
    new_qty = max(0, int(current) + quantity_change)
    if quantity_change < 0 and new_qty == 0 and abs(quantity_change) > int(current):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot reduce stock below 0. Current: {current}, Requested change: {quantity_change}.",
        )
    db.execute(
        text("UPDATE inventory SET quantity = :qty WHERE id = :id"),
        {"qty": new_qty, "id": item_id},
    )


# ── Routes ────────────────────────────────────────────────────────────────────
@router.get("/", summary="List inventory items")
def list_inventory(
    search: str = Query(""),
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    _=Depends(get_current_user),
):
    rows, total = _list_inventory(db, search, page, per_page)
    return {"data": rows, "total": total, "page": page, "per_page": per_page}


@router.post("/", summary="Add inventory item (Admin)", status_code=201)
def add_item(
    body: Dict[str, Any],
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("admin")),
):
    result = validator.validate_all(db, "inventory", body, operation="create")
    if not result.ok:
        raise HTTPException(422, detail=result.errors)
    sql = text("""
        INSERT INTO inventory (item_name, brand_id, category_id, supplier_id, quantity, unit_price, status)
        VALUES (:item_name, :brand_id, :category_id, :supplier_id, :quantity, :unit_price, 1)
    """)
    with managed_transaction(db):
        new_id = db.execute(sql, body).lastrowid
        log_operation(db, current_user["user_id"], current_user["role"],
                      "CREATE", "inventory", new_id, after=body)
    return {"message": "Item added.", "item_id": new_id}


@router.patch("/{item_id}/stock", summary="Adjust stock quantity (Admin)")
def adjust_stock(
    item_id: int,
    body: Dict[str, Any],
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("admin")),
):
    change = int(body.get("quantity_change", 0))
    reason = body.get("reason", "manual adjustment")
    with managed_transaction(db):
        _update_stock(db, item_id, change, reason)
        log_operation(db, current_user["user_id"], current_user["role"],
                      "UPDATE", "inventory", item_id,
                      after={"quantity_change": change, "reason": reason})
    return {"message": f"Stock adjusted by {change}.", "item_id": item_id}


@router.get("/suppliers", summary="List suppliers")
def list_suppliers(db: Session = Depends(get_db), _=Depends(get_current_user)):
    rows = db.execute(text("SELECT * FROM inventory_supplier WHERE status != 0")).mappings().all()
    return [dict(r) for r in rows]


@router.get("/categories", summary="List inventory categories")
def list_categories(db: Session = Depends(get_db), _=Depends(get_current_user)):
    rows = db.execute(text("SELECT * FROM inventory_category WHERE status != 0")).mappings().all()
    return [dict(r) for r in rows]
