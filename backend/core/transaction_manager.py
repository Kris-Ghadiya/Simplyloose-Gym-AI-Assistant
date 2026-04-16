"""
Transaction Manager — wraps all write operations in a safe DB transaction.

Usage:
    with managed_transaction(db):
        db.execute(...)
        db.execute(...)
    # auto-committed; rolled back on any exception
"""
from __future__ import annotations

import logging
from contextlib import contextmanager
from typing import Generator

from fastapi import HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


@contextmanager
def managed_transaction(db: Session) -> Generator[None, None, None]:
    """
    Context manager that commits on success and rolls back on failure.
    Re-raises database errors as HTTP 500 with a safe message.
    """
    try:
        yield
        db.commit()
        logger.debug("Transaction committed successfully.")
    except HTTPException:
        db.rollback()
        logger.debug("Transaction rolled back (HTTPException).")
        raise
    except SQLAlchemyError as exc:
        db.rollback()
        logger.error("Transaction rolled back due to DB error: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database operation failed. The transaction was rolled back.",
        ) from exc
    except Exception as exc:
        db.rollback()
        logger.exception("Transaction rolled back due to unexpected error: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred. The transaction was rolled back.",
        ) from exc


def safe_execute(db: Session, sql, params: dict | None = None) -> any:
    """
    Execute a single statement inside the current transaction.
    Wraps SQLAlchemy exceptions into HTTP-friendly errors.
    """
    try:
        result = db.execute(sql, params or {})
        return result
    except SQLAlchemyError as exc:
        logger.error("safe_execute error: %s | SQL: %s | Params: %s", exc, sql, params)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database query failed.",
        ) from exc
