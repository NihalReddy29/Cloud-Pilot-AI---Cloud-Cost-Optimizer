"""Unit tests — report CSV row shaping."""

from __future__ import annotations

import pytest
from app.services.report_export import csv_bytes

pytestmark = pytest.mark.unit


def test_csv_bytes_includes_kpis_and_recommendations() -> None:
    summary = {
        "kpis": {"estimated_monthly_cost": 100.5, "resource_count": 3},
        "recommendations": [{"title": "Downsize", "savings": 40}],
        "highlights": ["Cost stable"],
    }
    raw = csv_bytes(summary).decode("utf-8")
    assert "section,key,value" in raw
    assert "estimated_monthly_cost" in raw
    assert "Downsize" in raw
    assert "Cost stable" in raw


def test_csv_bytes_empty_summary_has_meta_row() -> None:
    raw = csv_bytes({}).decode("utf-8")
    assert "meta" in raw
