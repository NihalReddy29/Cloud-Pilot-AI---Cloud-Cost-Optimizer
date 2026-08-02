"""Celery job unit/integration tests (eager mode — no live worker required)."""

from __future__ import annotations

import uuid

import pytest
from app.database.session import SessionLocal, engine
from app.models.enums import UserRole
from app.models.organization import Organization
from app.models.user import User
from app.scheduler.beat_schedule import BEAT_SCHEDULE
from app.workers.celery_app import celery_app
from app.workers.tasks.health import ping
from app.workers.tasks.pipeline import hourly_pipeline_sync
from sqlalchemy import text
from sqlalchemy.exc import OperationalError


def _db_available() -> bool:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except OperationalError:
        return False


@pytest.fixture()
def eager_celery() -> None:
    celery_app.conf.task_always_eager = True
    celery_app.conf.task_eager_propagates = True
    yield
    celery_app.conf.task_always_eager = False
    celery_app.conf.task_eager_propagates = False


def test_beat_schedule_has_hourly_pipeline() -> None:
    assert "hourly-finops-pipeline" in BEAT_SCHEDULE
    assert BEAT_SCHEDULE["hourly-finops-pipeline"]["task"] == "cloudpilot.hourly_pipeline"


def test_celery_broker_is_redis() -> None:
    assert celery_app.conf.broker_url.startswith("redis://")
    assert celery_app.conf.result_backend.startswith("redis://")


def test_ping_task(eager_celery: None) -> None:
    assert ping.delay().get() == "pong"


@pytest.mark.skipif(not _db_available(), reason="PostgreSQL unavailable")
def test_hourly_pipeline_sync_creates_artifacts(eager_celery: None) -> None:
    slug = f"celery-{uuid.uuid4().hex[:8]}"
    session = SessionLocal()
    try:
        org = Organization(name="Celery Test Org", slug=slug)
        session.add(org)
        session.flush()
        user = User(
            organization_id=org.id,
            email=f"{slug}@example.com",
            hashed_password="x",
            full_name="Celery Tester",
            role=UserRole.OWNER,
        )
        session.add(user)
        session.commit()
        org_id = str(org.id)
    finally:
        session.close()

    result = hourly_pipeline_sync(org_id)
    assert result["status"] == "completed"
    assert result["metrics"]["metrics_inserted"] >= 1
    assert result["ml"]["forecasts_created"] >= 1
    assert result["cache"]["organizations_warmed"] >= 1
    assert result["reports"]["reports_created"] >= 1
    # Alerts depend on forecast threshold; stub forecast is 1250 > 1000
    assert result["alerts"]["alerts_created"] >= 1

    # cleanup
    session = SessionLocal()
    try:
        org = session.query(Organization).filter_by(slug=slug).one_or_none()
        if org is not None:
            session.delete(org)
            session.commit()
    finally:
        session.close()
