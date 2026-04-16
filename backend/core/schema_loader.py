"""
Schema Loader — reads column metadata from MySQL information_schema.

Results are cached in-memory per (db_name, table_name) with a 5-minute TTL
so we aren't hammering information_schema on every request.
"""
from __future__ import annotations

import logging
import time
from typing import Any, Dict, List, Optional

from sqlalchemy import text
from sqlalchemy.orm import Session

from config import settings

logger = logging.getLogger(__name__)

# Simple in-process TTL cache: {cache_key: (timestamp, data)}
_cache: Dict[str, tuple[float, Any]] = {}
_CACHE_TTL = 300  # seconds


def _cache_key(table_name: str) -> str:
    return f"{settings.db_name}::{table_name}"


def _get_cached(key: str) -> Optional[Any]:
    entry = _cache.get(key)
    if entry and (time.time() - entry[0]) < _CACHE_TTL:
        return entry[1]
    return None


def _set_cached(key: str, data: Any) -> None:
    _cache[key] = (time.time(), data)


def load_table_schema(db: Session, table_name: str) -> List[Dict[str, Any]]:
    """
    Return a list of column descriptors for *table_name*.

    Each descriptor:
    {
        "column_name": str,
        "data_type": str,         # int, varchar, datetime, ...
        "is_nullable": bool,
        "column_default": str | None,
        "character_maximum_length": int | None,
        "column_comment": str,
    }
    """
    key = _cache_key(table_name)
    cached = _get_cached(key)
    if cached is not None:
        return cached

    sql = text("""
        SELECT
            COLUMN_NAME        AS column_name,
            DATA_TYPE          AS data_type,
            IS_NULLABLE        AS is_nullable,
            COLUMN_DEFAULT     AS column_default,
            CHARACTER_MAXIMUM_LENGTH AS character_maximum_length,
            COLUMN_COMMENT     AS column_comment
        FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = :schema
          AND TABLE_NAME   = :table
        ORDER BY ORDINAL_POSITION
    """)

    rows = db.execute(sql, {"schema": settings.db_name, "table": table_name}).mappings().all()
    result: List[Dict[str, Any]] = []
    for row in rows:
        result.append({
            "column_name": row["column_name"],
            "data_type": row["data_type"].lower(),
            "is_nullable": row["is_nullable"].upper() == "YES",
            "column_default": row["column_default"],
            "character_maximum_length": row["character_maximum_length"],
            "column_comment": row["column_comment"] or "",
        })

    if not result:
        logger.warning("schema_loader: table '%s' not found or has no columns", table_name)

    _set_cached(key, result)
    return result


def get_required_columns(db: Session, table_name: str) -> List[str]:
    """Return column names that are NOT NULL and have no default."""
    schema = load_table_schema(db, table_name)
    return [
        col["column_name"]
        for col in schema
        if not col["is_nullable"] and col["column_default"] is None
    ]


def get_column_names(db: Session, table_name: str) -> List[str]:
    """Return all column names for a table."""
    return [col["column_name"] for col in load_table_schema(db, table_name)]


def table_exists(db: Session, table_name: str) -> bool:
    """Check whether a table exists in the current database."""
    sql = text("""
        SELECT COUNT(*) AS cnt
        FROM information_schema.TABLES
        WHERE TABLE_SCHEMA = :schema AND TABLE_NAME = :table
    """)
    row = db.execute(sql, {"schema": settings.db_name, "table": table_name}).scalar_one()
    return int(row) > 0


def column_exists(db: Session, table_name: str, column_name: str) -> bool:
    """Check whether a specific column exists in a table."""
    schema = load_table_schema(db, table_name)
    return any(col["column_name"] == column_name for col in schema)


def invalidate_cache(table_name: str | None = None) -> None:
    """Evict one or all entries from the schema cache."""
    if table_name is None:
        _cache.clear()
    else:
        _cache.pop(_cache_key(table_name), None)
