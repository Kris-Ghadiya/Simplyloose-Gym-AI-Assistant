"""Class domain business rules."""
from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from domains.class_.queries import get_class_by_id, is_member_registered


def validate_capacity(db: Session, class_id: int) -> None:
    """Raise 409 if the class is at full capacity."""
    cls = get_class_by_id(db, class_id)
    if not cls:
        raise HTTPException(404, detail=f"Class {class_id} not found.")
    max_cap = int(cls.get("max_capacity") or 0)
    registered = int(cls.get("registered_count") or 0)
    if max_cap > 0 and registered >= max_cap:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Class '{cls['class_name']}' is full ({registered}/{max_cap} seats taken).",
        )


def validate_not_already_registered(db: Session, class_id: int, member_id: int) -> None:
    if is_member_registered(db, class_id, member_id):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Member {member_id} is already registered for class {class_id}.",
        )
