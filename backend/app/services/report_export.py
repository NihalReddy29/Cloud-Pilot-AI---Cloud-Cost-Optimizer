"""PDF and CSV exporters for FinOps reports."""

from __future__ import annotations

import csv
import io
from pathlib import Path
from typing import Any


def write_csv_report(path: Path, summary: dict[str, Any]) -> Path:
    """Write a tabular CSV derived from the report summary payload."""
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = _csv_rows(summary)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        for row in rows:
            writer.writerow(row)
    return path


def write_pdf_report(
    path: Path,
    *,
    title: str,
    report_type: str,
    period_start: str | None,
    period_end: str | None,
    summary: dict[str, Any],
) -> Path:
    """Write a simple multi-section PDF using reportlab."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import inch
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table

    path.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(path),
        pagesize=letter,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
        title=title,
    )
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="Section",
            parent=styles["Heading2"],
            spaceBefore=14,
            spaceAfter=8,
            textColor=colors.HexColor("#0f766e"),
        )
    )
    styles.add(
        ParagraphStyle(
            name="BodyMuted",
            parent=styles["Normal"],
            textColor=colors.HexColor("#475569"),
            spaceAfter=6,
        )
    )

    story: list[Any] = [
        Paragraph("CloudPilot AI", styles["Heading1"]),
        Paragraph(title, styles["Heading2"]),
        Paragraph(
            f"Type: {report_type} · Period: {period_start or '—'} → {period_end or '—'}",
            styles["BodyMuted"],
        ),
        Spacer(1, 8),
    ]

    kpis = summary.get("kpis") or {}
    if kpis:
        story.append(Paragraph("Key metrics", styles["Section"]))
        kpi_table = Table(
            [["Metric", "Value"]] + [[_label(k), _fmt(v)] for k, v in kpis.items()],
            colWidths=[3.2 * inch, 3.2 * inch],
        )
        kpi_table.setStyle(_table_style())
        story.append(kpi_table)

    for section_key, section_title in (
        ("highlights", "Highlights"),
        ("forecast", "Forecast"),
        ("recommendations", "Recommendations"),
        ("resources", "Top resources"),
        ("notes", "Notes"),
    ):
        block = summary.get(section_key)
        if not block:
            continue
        story.append(Paragraph(section_title, styles["Section"]))
        if isinstance(block, list):
            if block and isinstance(block[0], dict):
                headers = list(block[0].keys())
                data = [headers] + [[_fmt(row.get(h)) for h in headers] for row in block[:25]]
                table = Table(data, repeatRows=1)
                table.setStyle(_table_style())
                story.append(table)
            else:
                for item in block[:30]:
                    story.append(Paragraph(f"• {_fmt(item)}", styles["Normal"]))
        elif isinstance(block, dict):
            table = Table(
                [["Field", "Value"]] + [[_label(k), _fmt(v)] for k, v in block.items()],
                colWidths=[2.6 * inch, 3.8 * inch],
            )
            table.setStyle(_table_style())
            story.append(table)
        else:
            story.append(Paragraph(_fmt(block), styles["Normal"]))

    doc.build(story)
    return path


def csv_bytes(summary: dict[str, Any]) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    for row in _csv_rows(summary):
        writer.writerow(row)
    return buffer.getvalue().encode("utf-8")


def _csv_rows(summary: dict[str, Any]) -> list[list[str]]:
    rows: list[list[str]] = [["section", "key", "value"]]
    for key, value in (summary.get("kpis") or {}).items():
        rows.append(["kpis", key, _fmt(value)])

    for section in ("highlights", "notes"):
        block = summary.get(section)
        if isinstance(block, list):
            for idx, item in enumerate(block):
                rows.append([section, str(idx), _fmt(item)])
        elif isinstance(block, dict):
            for k, v in block.items():
                rows.append([section, k, _fmt(v)])

    for section in ("recommendations", "resources", "forecast_points"):
        block = summary.get(section)
        if not isinstance(block, list):
            continue
        for idx, item in enumerate(block):
            if isinstance(item, dict):
                for k, v in item.items():
                    rows.append([section, f"{idx}.{k}", _fmt(v)])
            else:
                rows.append([section, str(idx), _fmt(item)])

    forecast = summary.get("forecast")
    if isinstance(forecast, dict):
        for k, v in forecast.items():
            rows.append(["forecast", k, _fmt(v)])

    if len(rows) == 1:
        rows.append(["meta", "empty", "true"])
    return rows


def _table_style():
    from reportlab.lib import colors
    from reportlab.platypus import TableStyle

    return TableStyle(
        [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f766e")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cbd5e1")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]
    )


def _label(key: str) -> str:
    return str(key).replace("_", " ").title()


def _fmt(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, float):
        return f"{value:.4f}".rstrip("0").rstrip(".")
    if isinstance(value, (list, dict)):
        return str(value)
    return str(value)
