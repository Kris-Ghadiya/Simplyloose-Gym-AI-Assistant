"""
Intent Detector — classifies a user message into a structured intent.

LLM path:  Message → ChatOpenAI → structured JSON
Fallback:  Keyword-based rule engine (no API key required)

Output schema:
{
  "intent":  "query_data" | "write_data" | "generate_report" | "unknown",
  "domain":  "membership" | "class" | "revenue" | "inventory" | "employee" | "health" | "general",
  "action":  str,      # e.g. "list_expiring", "create_member", "monthly_revenue"
  "params":  dict,     # extracted parameters from the message
  "confidence": float  # 0.0–1.0
}
"""
from __future__ import annotations

import json
import logging
import re
from typing import Any, Dict

from ai.llm_provider import get_llm

logger = logging.getLogger(__name__)

# ── System prompt for LLM intent detection ────────────────────────────────────
_SYSTEM_PROMPT = """You are an intent classifier for a Gym ERP system.

Classify the user message into exactly this JSON structure:
{
  "intent": "<query_data|write_data|generate_report|unknown>",
  "domain": "<membership|class|revenue|inventory|employee|health|general>",
  "action": "<snake_case_action_name>",
  "params": {},
  "confidence": <0.0-1.0>
}

Available actions by domain:
- membership: list_members, get_member, create_member, register_membership, renew_membership, list_expiring, list_plans, delete_member
- class: list_classes, get_class, create_class, register_to_class, unregister_from_class, list_categories
- revenue: monthly_revenue, yearly_chart, payment_history, category_breakdown
- inventory: list_inventory, add_item, adjust_stock, list_suppliers
- employee: list_employees, get_attendance, get_salary_slip, mark_attendance
- health: get_assessments, add_assessment, calorie_stats, list_exercises

Return ONLY the JSON object, no explanation."""


# ── Rule-based fallback ───────────────────────────────────────────────────────
_RULES = [
    # Membership
    (r"expir(ing|ed|ation)|renew", "membership", "list_expiring", "query_data"),
    (r"(add|create|new)\s+(member|customer|client)", "membership", "create_member", "write_data"),
    (r"(register|enroll|sign.?up)\s+membership", "membership", "register_membership", "write_data"),
    (r"(renew|extend)\s+membership", "membership", "renew_membership", "write_data"),
    (r"(list|show|get|all)\s+member", "membership", "list_members", "query_data"),
    (r"(member|profile)\s+\d+", "membership", "get_member", "query_data"),
    (r"plan(s)?|membership plan", "membership", "list_plans", "query_data"),
    # Class
    (r"(add|create|new)\s+class", "class", "create_class", "write_data"),
    (r"(register|enroll|sign.?up)\s+(to|for)?\s+class", "class", "register_to_class", "write_data"),
    (r"(list|show|available)\s+class", "class", "list_classes", "query_data"),
    (r"class capacity|full class|seats", "class", "get_class", "query_data"),
    # Revenue
    (r"revenue\s+(last|this|past)?\s*month|monthly revenue", "revenue", "monthly_revenue", "generate_report"),
    (r"revenue.*year|yearly|annual revenue", "revenue", "yearly_chart", "generate_report"),
    (r"payment history|payment(s)?", "revenue", "payment_history", "query_data"),
    (r"revenue by category|category breakdown", "revenue", "category_breakdown", "generate_report"),
    # Inventory
    (r"(list|show|stock|inventory)", "inventory", "list_inventory", "query_data"),
    (r"(add|new)\s+(item|product|stock)", "inventory", "add_item", "write_data"),
    (r"(adjust|update|change)\s+stock", "inventory", "adjust_stock", "write_data"),
    (r"supplier(s)?", "inventory", "list_suppliers", "query_data"),
    # Employee
    (r"(list|show|all)\s+employee", "employee", "list_employees", "query_data"),
    (r"attendance", "employee", "get_attendance", "query_data"),
    (r"salary|salary slip|payslip", "employee", "get_salary_slip", "query_data"),
    (r"mark attendance", "employee", "mark_attendance", "write_data"),
    # Health
    (r"assessment|body assessment", "health", "get_assessments", "query_data"),
    (r"(add|record)\s+assessment", "health", "add_assessment", "write_data"),
    (r"calorie|calori", "health", "calorie_stats", "query_data"),
    (r"exercise(s)?", "health", "list_exercises", "query_data"),
]


def _rule_based_classify(message: str) -> Dict[str, Any]:
    """Keyword-matching fallback when no LLM is available."""
    msg_lower = message.lower()
    for pattern, domain, action, intent in _RULES:
        if re.search(pattern, msg_lower):
            # Try to extract a numeric param (e.g. member ID, days)
            numbers = re.findall(r"\d+", message)
            params: Dict[str, Any] = {}
            if numbers:
                params["extracted_number"] = int(numbers[0])
            return {
                "intent": intent,
                "domain": domain,
                "action": action,
                "params": params,
                "confidence": 0.75,
                "source": "rule_based",
            }
    return {
        "intent": "unknown",
        "domain": "general",
        "action": "unknown",
        "params": {},
        "confidence": 0.0,
        "source": "rule_based",
    }


def _llm_classify(message: str) -> Dict[str, Any] | None:
    """Use LangChain + OpenAI to classify the intent."""
    llm = get_llm()
    if llm is None:
        return None
    try:
        from langchain_core.messages import HumanMessage, SystemMessage
        response = llm.invoke([
            SystemMessage(content=_SYSTEM_PROMPT),
            HumanMessage(content=message),
        ])
        raw = response.content.strip()
        # Strip potential markdown code fences
        raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.MULTILINE)
        parsed = json.loads(raw)
        parsed["source"] = "llm"
        return parsed
    except Exception as exc:
        logger.warning("LLM classification failed (%s), falling back to rules.", exc)
        return None


def detect_intent(message: str) -> Dict[str, Any]:
    """
    Primary entry point.  Tries LLM first; falls back to rule-based if unavailable.
    """
    result = _llm_classify(message) or _rule_based_classify(message)
    logger.info(
        "Intent detected: intent=%s domain=%s action=%s confidence=%.2f source=%s",
        result["intent"], result["domain"], result["action"],
        result["confidence"], result.get("source", "?"),
    )
    return result
