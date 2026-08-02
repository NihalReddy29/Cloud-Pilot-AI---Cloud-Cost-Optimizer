"""Tests for report CSV/PDF export helpers."""

from __future__ import annotations

from pathlib import Path

from app.services.report_export import csv_bytes, write_csv_report, write_pdf_report


def test_write_csv_and_pdf(tmp_path: Path) -> None:
    summary = {
        "kpis": {"estimated_monthly_cost": 1200.5, "resource_count": 12},
        "highlights": ["Spend up slightly", "3 pending recommendations"],
        "recommendations": [
            {"title": "Downsize i-abc", "savings": 120.0, "status": "pending"},
        ],
        "notes": {"source": "test"},
    }
    csv_path = write_csv_report(tmp_path / "r.csv", summary)
    pdf_path = write_pdf_report(
        tmp_path / "r.pdf",
        title="Monthly cost summary",
        report_type="cost_summary",
        period_start="2026-07-01",
        period_end="2026-07-31",
        summary=summary,
    )
    assert csv_path.is_file()
    assert pdf_path.is_file()
    assert pdf_path.stat().st_size > 500
    raw = csv_path.read_text(encoding="utf-8")
    assert "estimated_monthly_cost" in raw
    assert "Downsize" in raw
    assert b"section,key,value" in csv_bytes(summary)
