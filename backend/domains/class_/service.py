"""Class domain service layer."""
from __future__ import annotations

from typing import Any, Dict, List

from fastapi import HTTPException
from sqlalchemy.orm import Session

from core.validator import validator
from core.transaction_manager import managed_transaction
from core.audit_logger import log_operation
from domains.class_ import queries as q
from domains.class_.rules import validate_capacity, validate_not_already_registered


def list_classes(db: Session, page: int = 1, per_page: int = 20) -> Dict[str, Any]:
    rows, total = q.list_classes(db, page, per_page)
    return {"data": rows, "total": total, "page": page, "per_page": per_page}


def get_class(db: Session, class_id: int) -> Dict[str, Any]:
    cls = q.get_class_by_id(db, class_id)
    if not cls:
        raise HTTPException(404, detail=f"Class {class_id} not found.")
    registrations = q.get_class_registrations(db, class_id)
    return {**cls, "registrations": registrations}


def create_class(db: Session, data: Dict[str, Any], current_user: dict) -> Dict[str, Any]:
    result = validator.validate_all(db, "class_master", data, operation="create")
    if not result.ok:
        raise HTTPException(422, detail=result.errors)

    with managed_transaction(db):
        new_id = q.create_class(db, data)
        log_operation(db, current_user["user_id"], current_user["role"],
                      "CREATE", "class_master", new_id, after=data)
    return {"message": "Class created.", "class_id": new_id}


def register_member(
    db: Session, class_id: int, member_id: int, current_user: dict
) -> Dict[str, Any]:
    validate_capacity(db, class_id)
    validate_not_already_registered(db, class_id, member_id)

    with managed_transaction(db):
        reg_id = q.register_member_to_class(db, class_id, member_id)
        log_operation(db, current_user["user_id"], current_user["role"],
                      "CREATE", "membership_class_register_master", reg_id,
                      after={"class_id": class_id, "member_id": member_id})

    return {"message": "Member registered to class.", "registration_id": reg_id}


def unregister_member(
    db: Session, class_id: int, member_id: int, current_user: dict
) -> Dict[str, Any]:
    with managed_transaction(db):
        q.unregister_member(db, class_id, member_id)
        log_operation(db, current_user["user_id"], current_user["role"],
                      "SOFT_DELETE", "membership_class_register_master", None,
                      before={"class_id": class_id, "member_id": member_id})
    return {"message": "Member unregistered from class."}


def list_categories(db: Session) -> List[Dict[str, Any]]:
    return q.list_categories(db)
