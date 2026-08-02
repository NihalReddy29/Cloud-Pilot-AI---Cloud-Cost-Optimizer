"""Scheduler package — Celery Beat schedules."""

from app.scheduler.beat_schedule import BEAT_SCHEDULE

__all__ = ["BEAT_SCHEDULE"]
