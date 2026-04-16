"""
Audit Logger — records every write operation for compliance and debugging.

Writes to:
  1. The application log (always)
  2. An append-only audit.log file (configurable path)
  3. An `audit_log` table in the database IF it exists

Audit record structure:
  timestamp | user_id | role | action | table | record_id | summary
"""
from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from sqlalchemy import text
from sqlalchemy.orm import Session

from config import settings

logger = logging.getLogger("audit")


def _ensure_log_dir() -> None:
    log_path = os.path.dirname(settings.audit_log_file)
    if log_path:
        os.makedirs(log_path, exist_ok=True)


def _write_to_file(entry: Dict[str, Any]) -> None:
    """Append a JSON audit entry to the audit log file."""
    try:
        _ensure_log_dir()
        with open(settings.audit_log_file, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, default=str) + "\n")
    except Exception as exc:
        logger.error("Failed to write audit log to file: %s", exc)


def _write_to_db(db: Session, entry: Dict[str, Any]) -> None:
    """Attempt to insert an audit record into the `audit_log` table if it exists."""
    try:
        # Check if the table exists first (cached after first run)
        check = text("""
            SELECT COUNT(*) FROM information_schema.TABLES
            WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'audit_log'
        """)
        exists = db.execute(check).scalar_one()
        if not int(exists):
            return

        sql = text("""
            INSERT INTO audit_log
                (user_id, role, action, table_name, record_id, summary, created_at)
            VALUES
                (:user_id, :role, :action, :table_name, :record_id, :summary, :created_at)
        """)
        db.execute(sql, {
            "user_id": entry.get("user_id"),
            "role": entry.get("role"),
            "action": entry.get("action"),
            "table_name": entry.get("table"),
            "record_id": entry.get("record_id"),
            "summary": json.dumps(entry.get("changes", {}), default=str)[:2000],
            "created_at": entry.get("timestamp"),
        })
        # Note: no commit here — caller manages the transaction
    except Exception as exc:
        # Audit failures must never break the main operation
        logger.warning("audit_log DB write failed (non-fatal): %s", exc)


def log_operation(
    db: Session,
    user_id: int,
    role: str,
    action: str,
    table: str,
    record_id: Optional[int | str] = None,
    before: Optional[Dict[str, Any]] = None,
    after: Optional[Dict[str, Any]] = None,
    extra: Optional[Dict[str, Any]] = None,
) -> None:
    """
    Record a write operation.

    Args:
        action: "CREATE" | "UPDATE" | "DELETE" | "SOFT_DELETE" | "LOGIN" | ...
        before: snapshot of the record before the change (for UPDATE/DELETE)
        after:  snapshot of the record after the change (for CREATE/UPDATE)
    """
    entry: Dict[str, Any] = {
        "timestamp": datetime.now(tz=timezone.utc).isoformat(),
        "user_id": user_id,
        "role": role,
        "action": action.upper(),
        "table": table,
        "record_id": record_id,
        "changes": {
            "before": before or {},
            "after": after or {},
        },
    }
    if extra:
        entry.update(extra)

    # Always log to the application logger
    logger.info(
        "AUDIT | %s | user=%s | table=%s | record=%s",
        action.upper(), user_id, table, record_id,
    )

    # Persist to file and optionally to DB
    _write_to_file(entry)
    _write_to_db(db, entry)
