"""
Response Formatter — converts domain service results into structured chat responses.

Each response has a `response_type` that the frontend uses to decide how to render it:
  - "table"   → render as a data table
  - "chart"   → render as a Recharts bar/line chart
  - "form"    → render as a dynamic form
  - "summary" → render as a stat card
  - "text"    → render as plain text
  - "error"   → render as an error message
"""
from __future__ import annotations

from typing import Any, Dict, List


def format_table(
    title: str,
    data: List[Dict[str, Any]],
    meta: Dict[str, Any] | None = None,
) -> Dict[str, Any]:
    if not data:
        return format_text(f"No records found for '{title}'.")
    columns = list(data[0].keys()) if data else []
    return {
        "response_type": "table",
        "title": title,
        "columns": columns,
        "rows": data,
        "total": meta.get("total") if meta else len(data),
    }


def format_chart(
    title: str,
    data: List[Dict[str, Any]],
    chart_type: str = "bar",
    x_key: str = "label",
    y_key: str = "value",
) -> Dict[str, Any]:
    return {
        "response_type": "chart",
        "title": title,
        "chart_type": chart_type,
        "x_key": x_key,
        "y_key": y_key,
        "data": data,
    }


def format_summary(title: str, data: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "response_type": "summary",
        "title": title,
        "data": data,
    }


def format_form(action: str, schema: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "response_type": "form",
        "message": f"Please fill in the form below to {action.replace('_', ' ')}.",
        "schema": schema,
    }


def format_text(message: str) -> Dict[str, Any]:
    return {"response_type": "text", "message": message}


def format_error(message: str) -> Dict[str, Any]:
    return {"response_type": "error", "message": message}


def format_unknown() -> Dict[str, Any]:
    return format_text(
        "I'm not sure how to help with that. Try asking things like:\n"
        "• 'Show expiring memberships'\n"
        "• 'Show revenue last month'\n"
        "• 'List available classes'\n"
        "• 'Add new member'\n"
        "• 'Show inventory'"
    )


def format_response(router_result: Dict[str, Any], form_schema: Dict[str, Any] | None = None) -> Dict[str, Any]:
    """Main entry point — converts a domain_router result into a frontend-ready response."""
    rtype = router_result.get("type", "unknown")
    title = router_result.get("title", "")
    data = router_result.get("data")

    if rtype == "table":
        meta = {k: v for k, v in router_result.items() if k not in ("type", "title", "data")}
        return format_table(title, data or [], meta)

    if rtype == "chart":
        return format_chart(
            title, data or [],
            chart_type=router_result.get("chart_type", "bar"),
            x_key=router_result.get("x_key", "label"),
            y_key=router_result.get("y_key", "value"),
        )

    if rtype == "summary":
        return format_summary(title, data or {})

    if rtype == "form":
        return format_form(router_result.get("action", ""), form_schema or {})

    return format_unknown()
