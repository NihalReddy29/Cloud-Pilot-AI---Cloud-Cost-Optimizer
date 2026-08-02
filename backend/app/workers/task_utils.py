"""Shared helpers for Celery tasks (DB session lifecycle)."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.database.session import SessionLocal

logger = get_logger(__name__)


@contextmanager
def task_session() -> Iterator[Session]:
    """
    Provide a request-scoped-style DB session for a worker task.

    Commits on success, rolls back on error, always closes.
    """
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        logger.exception("Celery task DB session rolled back")
        raise
    finally:
        session.close()
