"""Class domain routes."""
from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from auth.dependencies import get_current_user
from core.role_guard import require_roles
from database import get_db
from domains.class_ import service as svc

router = APIRouter()


@router.get("/", summary="List all classes")
def list_classes(
    page: int = Query(1, ge=1), per_page: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db), current_user: dict = Depends(get_current_user),
):
    return svc.list_classes(db, page, per_page)


@router.get("/categories", summary="List class categories")
def list_categories(db: Session = Depends(get_db), _=Depends(get_current_user)):
    return svc.list_categories(db)


@router.get("/{class_id}", summary="Get class detail with registrations")
def get_class(class_id: int, db: Session = Depends(get_db), _=Depends(get_current_user)):
    return svc.get_class(db, class_id)


@router.post("/", summary="Create a new class (Admin)", status_code=201)
def create_class(
    body: Dict[str, Any],
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("admin")),
):
    return svc.create_class(db, body, current_user)


@router.post("/{class_id}/register/{member_id}", summary="Register member to class")
def register(
    class_id: int, member_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("admin", "member")),
):
    return svc.register_member(db, class_id, member_id, current_user)


@router.delete("/{class_id}/unregister/{member_id}", summary="Unregister member from class")
def unregister(
    class_id: int, member_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("admin")),
):
    return svc.unregister_member(db, class_id, member_id, current_user)
