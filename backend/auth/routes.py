"""
Authentication routes.

POST /auth/login   — exchange credentials for a JWT
GET  /auth/me      — return current user profile
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from auth.jwt_handler import create_access_token
from auth.service import authenticate_user, get_user_by_id
from auth.dependencies import get_current_user
from database import get_db

router = APIRouter()


# ── Schemas ───────────────────────────────────────────────────────────────────
class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int
    role: str


# ── Endpoints ─────────────────────────────────────────────────────────────────
@router.post("/login", response_model=TokenResponse, summary="Obtain a JWT access token")
def login(body: LoginRequest, db: Session = Depends(get_db)):
    user = authenticate_user(db, body.username, body.password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = create_access_token(user_id=user["user_id"], role=user["role"])
    return TokenResponse(
        access_token=token,
        user_id=user["user_id"],
        role=user["role"],
    )


@router.get("/me", summary="Return the currently authenticated user's profile")
def get_me(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user = get_user_by_id(db, current_user["user_id"])
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return {
        "user_id": current_user["user_id"],
        "role": current_user["role"],
        **user,
    }
