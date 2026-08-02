"""Org-scoped report schedule preferences stored in Redis."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from app.cache.redis_client import get_redis_client
from app.core.exceptions import NotFoundError, ValidationAppError
from app.core.logging import get_logger
from app.models.enums import ReportType

logger = get_logger(__name__)

VALID_CADENCES = {"daily", "weekly", "monthly"}
VALID_FORMATS = {"pdf", "csv"}


class ReportScheduleService:
    """CRUD for report generation schedules (Redis-backed)."""

    def __init__(self, redis_client: Any | None = None) -> None:
        self._redis = redis_client

    def _client(self):
        if self._redis is not None:
            return self._redis
        return get_redis_client()

    def _key(self, organization_id: UUID) -> str:
        return f"cloudpilot:report_schedules:{organization_id}"

    def list_schedules(self, organization_id: UUID) -> list[dict[str, Any]]:
        client = self._client()
        raw = client.get(self._key(organization_id))
        if not raw:
            return []
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            return []
        if not isinstance(data, list):
            return []
        return data

    def create_schedule(
        self,
        organization_id: UUID,
        *,
        name: str,
        report_type: ReportType,
        formats: list[str],
        cadence: str,
        day_of_month: int = 1,
        enabled: bool = True,
    ) -> dict[str, Any]:
        cadence_norm = cadence.strip().lower()
        if cadence_norm not in VALID_CADENCES:
            raise ValidationAppError(
                f"Invalid cadence '{cadence}'. Allowed: {', '.join(sorted(VALID_CADENCES))}"
            )
        fmt = [f.strip().lower() for f in formats if f.strip()]
        if not fmt or any(f not in VALID_FORMATS for f in fmt):
            raise ValidationAppError("formats must be a non-empty subset of pdf, csv")
        if not 1 <= day_of_month <= 28:
            raise ValidationAppError("day_of_month must be between 1 and 28")

        item = {
            "id": str(uuid4()),
            "organization_id": str(organization_id),
            "name": name.strip() or f"{report_type.value} schedule",
            "report_type": report_type.value,
            "formats": fmt,
            "cadence": cadence_norm,
            "day_of_month": day_of_month,
            "enabled": enabled,
            "created_at": datetime.now(UTC).isoformat(),
            "last_run_at": None,
        }
        items = self.list_schedules(organization_id)
        items.append(item)
        self._save(organization_id, items)
        return item

    def delete_schedule(self, organization_id: UUID, schedule_id: str) -> dict[str, str]:
        items = self.list_schedules(organization_id)
        kept = [i for i in items if i.get("id") != schedule_id]
        if len(kept) == len(items):
            raise NotFoundError(f"Schedule not found: {schedule_id}")
        self._save(organization_id, kept)
        return {"message": "deleted", "id": schedule_id}

    def mark_run(self, organization_id: UUID, schedule_id: str) -> None:
        items = self.list_schedules(organization_id)
        changed = False
        now = datetime.now(UTC).isoformat()
        for item in items:
            if item.get("id") == schedule_id:
                item["last_run_at"] = now
                changed = True
                break
        if changed:
            self._save(organization_id, items)

    def due_schedules(
        self,
        organization_id: UUID,
        *,
        today: datetime | None = None,
    ) -> list[dict[str, Any]]:
        """Return enabled schedules that should run today."""
        now = today or datetime.now(UTC)
        due: list[dict[str, Any]] = []
        for item in self.list_schedules(organization_id):
            if not item.get("enabled", True):
                continue
            cadence = item.get("cadence")
            if cadence == "daily":
                due.append(item)
            elif cadence == "weekly" and now.weekday() == 0:
                due.append(item)
            elif cadence == "monthly" and now.day == int(item.get("day_of_month") or 1):
                due.append(item)
        return due

    def _save(self, organization_id: UUID, items: list[dict[str, Any]]) -> None:
        client = self._client()
        client.set(self._key(organization_id), json.dumps(items))
