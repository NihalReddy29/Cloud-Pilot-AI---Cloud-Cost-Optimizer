"""Integration — report content builder against live DB."""

from __future__ import annotations

import uuid

import pytest
from app.database.session import SessionLocal, engine
from app.models.enums import ReportType
from app.models.organization import Organization
from app.services.report_content_builder import ReportContentBuilder
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

pytestmark = pytest.mark.integration


def _db_available() -> bool:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except OperationalError:
        return False


@pytest.mark.skipif(not _db_available(), reason="PostgreSQL unavailable")
def test_content_builder_monthly_and_forecast() -> None:
    session = SessionLocal()
    try:
        org = Organization(name="Report Builder Org", slug=f"rb-{uuid.uuid4().hex[:8]}")
        session.add(org)
        session.flush()

        builder = ReportContentBuilder(session)
        monthly = builder.build(org.id, ReportType.COST_SUMMARY)
        assert monthly["report_kind"] == "monthly"
        assert "kpis" in monthly

        forecast = builder.build(org.id, ReportType.FORECAST)
        assert forecast["report_kind"] == "forecast"
        assert "trend" in forecast.get("kpis") or "forecast" in forecast

        recs = builder.build(org.id, ReportType.RECOMMENDATIONS)
        assert recs["report_kind"] == "recommendations"
    finally:
        session.rollback()
        session.close()
