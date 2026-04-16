"""
Data Integrity Validator — simulates FK, uniqueness, required-field, and type validation
since the production MySQL database has no constraints.

All validation errors are collected (not fail-fast) so the client sees the full
list of problems in one response.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from sqlalchemy import text
from sqlalchemy.orm import Session

from core.schema_loader import load_table_schema

logger = logging.getLogger(__name__)

# MySQL data type families for coercion
_INTEGER_TYPES = {"int", "tinyint", "smallint", "mediumint", "bigint"}
_FLOAT_TYPES = {"float", "double", "decimal", "numeric"}
_STRING_TYPES = {"varchar", "char", "text", "mediumtext", "longtext", "tinytext", "enum", "set"}
_DATE_TYPES = {"date", "datetime", "timestamp", "time", "year"}


@dataclass
class ValidationResult:
    ok: bool = True
    errors: List[str] = field(default_factory=list)

    def add_error(self, msg: str) -> None:
        self.ok = False
        self.errors.append(msg)

    def merge(self, other: "ValidationResult") -> None:
        if not other.ok:
            self.ok = False
            self.errors.extend(other.errors)


class DataValidator:
    """
    Orchestrates all validation checks before any write operation.

    Typical usage:
        validator = DataValidator()
        result = validator.validate_all(db, "membership_registration", data, operation="create")
        if not result.ok:
            raise HTTPException(422, detail=result.errors)
    """

    def validate_required(
        self, db: Session, table: str, data: Dict[str, Any]
    ) -> ValidationResult:
        """Ensure all NOT NULL, no-default columns are present and non-empty."""
        result = ValidationResult()
        schema = load_table_schema(db, table)
        # Skip auto-managed columns
        _skip = {"id", "created_at", "updated_at", "created_by", "updated_by"}

        for col in schema:
            if col["column_name"] in _skip:
                continue
            if not col["is_nullable"] and col["column_default"] is None:
                val = data.get(col["column_name"])
                if val is None or str(val).strip() == "":
                    result.add_error(
                        f"Field '{col['column_name']}' is required and cannot be empty."
                    )
        return result

    def validate_types(
        self, db: Session, table: str, data: Dict[str, Any]
    ) -> ValidationResult:
        """Validate and coerce data types according to the schema."""
        result = ValidationResult()
        schema = load_table_schema(db, table)
        col_map = {col["column_name"]: col for col in schema}

        for field_name, value in data.items():
            if value is None or field_name not in col_map:
                continue
            col = col_map[field_name]
            dtype = col["data_type"]

            if dtype in _INTEGER_TYPES:
                try:
                    int(value)
                except (ValueError, TypeError):
                    result.add_error(
                        f"Field '{field_name}' must be an integer (got: {value!r})."
                    )
            elif dtype in _FLOAT_TYPES:
                try:
                    float(value)
                except (ValueError, TypeError):
                    result.add_error(
                        f"Field '{field_name}' must be a number (got: {value!r})."
                    )
            elif dtype in _STRING_TYPES:
                max_len = col.get("character_maximum_length")
                if max_len and len(str(value)) > max_len:
                    result.add_error(
                        f"Field '{field_name}' exceeds maximum length of {max_len} characters."
                    )
        return result

    def validate_foreign_key(
        self,
        db: Session,
        ref_table: str,
        ref_col: str,
        value: Any,
        field_label: Optional[str] = None,
    ) -> ValidationResult:
        """Simulate FK check: ensure the referenced row exists."""
        result = ValidationResult()
        if value is None:
            return result
        label = field_label or f"{ref_table}.{ref_col}"
        sql = text(
            f"SELECT COUNT(*) FROM {ref_table} WHERE {ref_col} = :val LIMIT 1"  # noqa: S608
        )
        try:
            count = db.execute(sql, {"val": value}).scalar_one()
            if int(count) == 0:
                result.add_error(
                    f"Invalid reference: no record found in '{ref_table}' where {ref_col} = {value!r} (field: {label})."
                )
        except Exception as exc:
            logger.error("FK validation error for %s.%s: %s", ref_table, ref_col, exc)
            result.add_error(f"Could not validate reference for field '{label}'.")
        return result

    def validate_unique(
        self,
        db: Session,
        table: str,
        col: str,
        value: Any,
        exclude_id: Optional[int] = None,
        id_col: str = "id",
    ) -> ValidationResult:
        """Ensure a column value is unique within the table (simulated UNIQUE constraint)."""
        result = ValidationResult()
        if value is None:
            return result

        if exclude_id is not None:
            sql = text(
                f"SELECT COUNT(*) FROM {table} "  # noqa: S608
                f"WHERE {col} = :val AND {id_col} != :excl LIMIT 1"
            )
            count = db.execute(sql, {"val": value, "excl": exclude_id}).scalar_one()
        else:
            sql = text(
                f"SELECT COUNT(*) FROM {table} WHERE {col} = :val LIMIT 1"  # noqa: S608
            )
            count = db.execute(sql, {"val": value}).scalar_one()

        if int(count) > 0:
            result.add_error(
                f"A record with {col} = {value!r} already exists in '{table}'."
            )
        return result

    def validate_all(
        self,
        db: Session,
        table: str,
        data: Dict[str, Any],
        operation: str = "create",
        fk_checks: Optional[List[Dict[str, Any]]] = None,
        unique_checks: Optional[List[Dict[str, Any]]] = None,
    ) -> ValidationResult:
        """
        Run all validation checks.

        fk_checks: list of {ref_table, ref_col, value, field_label (opt)}
        unique_checks: list of {col, value, exclude_id (opt), id_col (opt)}
        """
        combined = ValidationResult()

        if operation == "create":
            combined.merge(self.validate_required(db, table, data))

        combined.merge(self.validate_types(db, table, data))

        for fk in (fk_checks or []):
            combined.merge(
                self.validate_foreign_key(
                    db,
                    fk["ref_table"],
                    fk["ref_col"],
                    fk["value"],
                    fk.get("field_label"),
                )
            )

        for uq in (unique_checks or []):
            combined.merge(
                self.validate_unique(
                    db,
                    table,
                    uq["col"],
                    uq["value"],
                    exclude_id=uq.get("exclude_id"),
                    id_col=uq.get("id_col", "id"),
                )
            )

        return combined


# Module-level singleton
validator = DataValidator()
