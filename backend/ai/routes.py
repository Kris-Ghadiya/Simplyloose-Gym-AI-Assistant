"""
Chat endpoint — the single entry point for all chatbot interactions.

Pipeline:
  POST /ai/chat
    → detect_intent(message)
    → role-check (guests get limited actions)
    → domain_router.route(domain, action, params, current_user)
    → form_schema_builder (if write_data intent)
    → response_formatter.format_response(result)
    → return structured JSON to frontend
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from auth.dependencies import get_current_user, get_optional_user
from database import get_db
from ai.intent_detector import detect_intent
from ai.domain_router import route
from ai.form_schema_builder import get_form_schema
from ai.response_formatter import format_response, format_error, format_text
from ai.llm_provider import llm_available

router = APIRouter()
logger = logging.getLogger(__name__)

# ── Request / Response schemas ────────────────────────────────────────────────
class ChatMessage(BaseModel):
    message: str
    context: Optional[List[Dict[str, Any]]] = []   # optional conversation history


class ChatResponse(BaseModel):
    response_type: str
    message: Optional[str] = None
    title: Optional[str] = None
    data: Optional[Any] = None
    columns: Optional[List[str]] = None
    rows: Optional[List[Dict[str, Any]]] = None
    total: Optional[int] = None
    schema_: Optional[Dict[str, Any]] = None
    intent: Optional[Dict[str, Any]] = None
    llm_powered: bool = False


# ── Role-based action allow-list ──────────────────────────────────────────────
_WRITE_ACTIONS = {
    "create_member", "register_membership", "renew_membership",
    "create_class", "register_to_class", "add_inventory_item",
    "adjust_stock", "mark_attendance", "add_assessment",
}
_ADMIN_ONLY = {
    "create_member", "register_membership", "renew_membership",
    "create_class", "add_inventory_item", "adjust_stock",
    "mark_attendance", "add_assessment",
}


def _check_role_for_action(role: str, action: str) -> None:
    if action in _ADMIN_ONLY and role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Action '{action}' requires admin privileges.",
        )


# ── Chat endpoint ─────────────────────────────────────────────────────────────
@router.post("/chat", summary="AI chatbot — send a natural language message")
def chat(
    body: ChatMessage,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
) -> Dict[str, Any]:
    message = body.message.strip()
    if not message:
        return format_error("Please enter a message.")

    role = current_user.get("role", "guest")

    # 1. Intent detection
    intent = detect_intent(message)
    domain = intent["domain"]
    action = intent["action"]
    params = intent["params"]

    logger.info("Chat | user=%s role=%s | intent=%s/%s", current_user["user_id"], role, domain, action)

    # 2. Role guard
    try:
        _check_role_for_action(role, action)
    except HTTPException as exc:
        return format_error(exc.detail)

    # 3. Route to domain service
    if intent["intent"] == "unknown":
        return format_text(
            "I'm not sure how to help with that. Try asking:\n"
            "• 'Show expiring memberships'\n"
            "• 'Revenue last month'\n"
            "• 'List available classes'\n"
            "• 'Add a new member'\n"
            "• 'Show inventory stock'"
        )

    try:
        router_result = route(db, domain, action, params, current_user)
    except HTTPException as exc:
        return format_error(exc.detail)
    except Exception as exc:
        logger.exception("Domain route error: %s", exc)
        return format_error("An error occurred while processing your request.")

    # 4. For write intents, return a form schema
    form_schema = None
    if router_result.get("type") == "form":
        form_schema = get_form_schema(router_result.get("action", action), db)

    # 5. Format final response
    response = format_response(router_result, form_schema)
    response["intent"] = intent
    response["llm_powered"] = llm_available()
    return response


@router.get("/chat/status", summary="Check AI assistant status")
def chat_status(_=Depends(get_current_user)):
    return {
        "llm_available": llm_available(),
        "mode": "llm" if llm_available() else "rule_based_fallback",
        "message": (
            "AI assistant powered by OpenAI LLM."
            if llm_available()
            else "AI assistant running in rule-based fallback mode (no OpenAI key configured)."
        ),
    }
