"""Celery health / connectivity tasks."""

from __future__ import annotations

from app.workers.celery_app import celery_app


@celery_app.task(name="cloudpilot.ping", bind=False)
def ping() -> str:
    """Verify worker can execute tasks."""
    return "pong"
