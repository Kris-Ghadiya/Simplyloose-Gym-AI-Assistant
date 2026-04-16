"""
Form Schema Builder — generates dynamic JSON form schemas for write operations.
The frontend uses these schemas to render forms without hardcoding field lists.
"""
from __future__ import annotations

from typing import Any, Dict, List

from sqlalchemy.orm import Session

from core.schema_loader import load_table_schema

# ── Static form definitions (override/extend schema_loader) ───────────────────
_FORM_SCHEMAS: Dict[str, Dict[str, Any]] = {
    "create_member": {
        "title": "Create New Member",
        "submit_endpoint": "POST /membership/members",
        "fields": [
            {"name": "first_name",    "label": "First Name",    "type": "text",   "required": True},
            {"name": "last_name",     "label": "Last Name",     "type": "text",   "required": True},
            {"name": "email",         "label": "Email",         "type": "email",  "required": True},
            {"name": "mobile_no",     "label": "Mobile No.",    "type": "text",   "required": True},
            {"name": "date_of_birth", "label": "Date of Birth", "type": "date",   "required": False},
            {"name": "gender",        "label": "Gender",        "type": "select", "required": False,
             "options": [{"label": "Male", "value": "M"}, {"label": "Female", "value": "F"}, {"label": "Other", "value": "O"}]},
            {"name": "address",       "label": "Address",       "type": "textarea","required": False},
            {"name": "city",          "label": "City",          "type": "text",   "required": False},
            {"name": "state",         "label": "State",         "type": "text",   "required": False},
            {"name": "pincode",       "label": "Pincode",       "type": "text",   "required": False},
            {"name": "join_date",     "label": "Join Date",     "type": "date",   "required": False},
        ],
    },
    "register_membership": {
        "title": "Register Membership",
        "submit_endpoint": "POST /membership/register",
        "fields": [
            {"name": "member_id",     "label": "Member ID",     "type": "number", "required": True},
            {"name": "plan_id",       "label": "Plan",          "type": "select", "required": True,
             "options_endpoint": "GET /membership/plans", "options_label": "plan_name", "options_value": "id"},
            {"name": "start_date",    "label": "Start Date",    "type": "date",   "required": False},
            {"name": "amount_paid",   "label": "Amount Paid",   "type": "number", "required": False},
            {"name": "payment_mode",  "label": "Payment Mode",  "type": "select", "required": False,
             "options": [{"label":"Cash","value":"cash"},{"label":"Card","value":"card"},{"label":"UPI","value":"upi"},{"label":"Online","value":"online"}]},
        ],
    },
    "renew_membership": {
        "title": "Renew Membership",
        "submit_endpoint": "PUT /membership/members/{member_id}/renew",
        "fields": [
            {"name": "member_id",   "label": "Member ID",   "type": "number", "required": True},
            {"name": "amount_paid", "label": "Amount Paid", "type": "number", "required": False},
        ],
    },
    "create_class": {
        "title": "Create New Class",
        "submit_endpoint": "POST /classes/",
        "fields": [
            {"name": "class_name",       "label": "Class Name",       "type": "text",   "required": True},
            {"name": "category_id",      "label": "Category",         "type": "select", "required": True,
             "options_endpoint": "GET /classes/categories", "options_label": "category_name", "options_value": "id"},
            {"name": "instructor_name",  "label": "Instructor",       "type": "text",   "required": False},
            {"name": "schedule_day",     "label": "Schedule Day",     "type": "select", "required": False,
             "options": [{"label":d,"value":d} for d in ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]]},
            {"name": "schedule_time",    "label": "Schedule Time",    "type": "time",   "required": False},
            {"name": "duration_minutes", "label": "Duration (mins)",  "type": "number", "required": False},
            {"name": "max_capacity",     "label": "Max Capacity",     "type": "number", "required": False},
        ],
    },
    "register_to_class": {
        "title": "Register Member to Class",
        "submit_endpoint": "POST /classes/{class_id}/register/{member_id}",
        "fields": [
            {"name": "class_id",  "label": "Class ID",  "type": "number", "required": True},
            {"name": "member_id", "label": "Member ID", "type": "number", "required": True},
        ],
    },
    "add_inventory_item": {
        "title": "Add Inventory Item",
        "submit_endpoint": "POST /inventory/",
        "fields": [
            {"name": "item_name",    "label": "Item Name",    "type": "text",   "required": True},
            {"name": "brand_id",     "label": "Brand",        "type": "select", "required": False,
             "options_endpoint": "GET /inventory/brands",    "options_label": "brand_name",    "options_value": "id"},
            {"name": "category_id",  "label": "Category",     "type": "select", "required": False,
             "options_endpoint": "GET /inventory/categories","options_label": "category_name", "options_value": "id"},
            {"name": "supplier_id",  "label": "Supplier",     "type": "select", "required": False,
             "options_endpoint": "GET /inventory/suppliers", "options_label": "supplier_name", "options_value": "id"},
            {"name": "quantity",     "label": "Quantity",     "type": "number", "required": True},
            {"name": "unit_price",   "label": "Unit Price",   "type": "number", "required": False},
        ],
    },
    "add_assessment": {
        "title": "Add Body Assessment",
        "submit_endpoint": "POST /health-domain/assessments",
        "fields": [
            {"name": "member_id",        "label": "Member ID",       "type": "number", "required": True},
            {"name": "assessment_date",  "label": "Date",            "type": "date",   "required": False},
            {"name": "weight",           "label": "Weight (kg)",     "type": "number", "required": False},
            {"name": "height",           "label": "Height (cm)",     "type": "number", "required": False},
            {"name": "bmi",              "label": "BMI",             "type": "number", "required": False},
            {"name": "body_fat_percent", "label": "Body Fat %",      "type": "number", "required": False},
            {"name": "muscle_mass",      "label": "Muscle Mass (kg)","type": "number", "required": False},
            {"name": "notes",            "label": "Notes",           "type": "textarea","required": False},
        ],
    },
    "get_attendance": {
        "title": "View Attendance",
        "submit_endpoint": "GET /employees/{employee_id}/attendance",
        "fields": [
            {"name": "employee_id", "label": "Employee ID", "type": "number", "required": True},
            {"name": "month",       "label": "Month",       "type": "number", "required": True, "min": 1, "max": 12},
            {"name": "year",        "label": "Year",        "type": "number", "required": True},
        ],
    },
}


def get_form_schema(action: str, db: Session | None = None) -> Dict[str, Any]:
    """Return the form schema for the given action name."""
    schema = _FORM_SCHEMAS.get(action)
    if schema:
        return {"action": action, **schema}
    return {
        "action": action,
        "title": action.replace("_", " ").title(),
        "fields": [],
        "error": f"No form schema defined for action '{action}'.",
    }


def build_schema_from_table(db: Session, table: str, submit_endpoint: str) -> Dict[str, Any]:
    """Dynamically build a form schema from information_schema column metadata."""
    cols = load_table_schema(db, table)
    _skip = {"id", "created_at", "updated_at", "status", "created_by"}
    fields: List[Dict[str, Any]] = []
    for col in cols:
        if col["column_name"] in _skip:
            continue
        dtype = col["data_type"]
        if dtype in ("int", "tinyint", "smallint", "bigint", "mediumint"):
            field_type = "number"
        elif dtype in ("date",):
            field_type = "date"
        elif dtype in ("datetime", "timestamp"):
            field_type = "datetime-local"
        elif dtype in ("text", "mediumtext", "longtext"):
            field_type = "textarea"
        else:
            field_type = "text"
        fields.append({
            "name": col["column_name"],
            "label": col["column_name"].replace("_", " ").title(),
            "type": field_type,
            "required": not col["is_nullable"] and col["column_default"] is None,
        })
    return {
        "title": table.replace("_", " ").title(),
        "submit_endpoint": submit_endpoint,
        "fields": fields,
    }
