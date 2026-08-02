"""Query helpers for recommendations and anomaly alerts (paginated lists)."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.pagination import Page, PaginationParams, SortParams, apply_sorting, paginate
from app.models.alert import Alert
from app.models.enums import (
    AlertSeverity,
    AlertStatus,
    AlertType,
    RecommendationCategory,
    RecommendationStatus,
)
from app.models.recommendation import Recommendation


class RecommendationQueryService:
    SORTABLE = {
        "created_at": Recommendation.created_at,
        "estimated_monthly_savings": Recommendation.estimated_monthly_savings,
        "confidence_score": Recommendation.confidence_score,
        "category": Recommendation.category,
        "status": Recommendation.status,
        "title": Recommendation.title,
    }

    def __init__(self, db: Session) -> None:
        self._db = db

    def list(
        self,
        organization_id: UUID,
        *,
        pagination: PaginationParams,
        sort: SortParams,
        category: RecommendationCategory | None = None,
        status: RecommendationStatus | None = None,
        cloud_resource_id: UUID | None = None,
    ) -> Page[dict[str, Any]]:
        stmt = select(Recommendation).where(Recommendation.organization_id == organization_id)
        if category is not None:
            stmt = stmt.where(Recommendation.category == category)
        if status is not None:
            stmt = stmt.where(Recommendation.status == status)
        if cloud_resource_id is not None:
            stmt = stmt.where(Recommendation.cloud_resource_id == cloud_resource_id)
        stmt = apply_sorting(stmt, Recommendation, sort, allowed=self.SORTABLE)
        rows, total = paginate(self._db, stmt, pagination)
        items = [
            {
                "id": str(r.id),
                "organization_id": str(r.organization_id),
                "cloud_resource_id": str(r.cloud_resource_id) if r.cloud_resource_id else None,
                "title": r.title,
                "description": r.description,
                "category": r.category.value if hasattr(r.category, "value") else str(r.category),
                "status": r.status.value if hasattr(r.status, "value") else str(r.status),
                "current_monthly_cost": float(r.current_monthly_cost)
                if r.current_monthly_cost
                else None,
                "estimated_monthly_savings": (
                    float(r.estimated_monthly_savings) if r.estimated_monthly_savings else None
                ),
                "confidence_score": float(r.confidence_score) if r.confidence_score else None,
                "explanation": r.explanation,
                "action_payload": r.action_payload,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ]
        return Page.from_parts(items, total=total, pagination=pagination)


class AnomalyQueryService:
    SORTABLE = {
        "created_at": Alert.created_at,
        "severity": Alert.severity,
        "status": Alert.status,
        "metric_value": Alert.metric_value,
        "title": Alert.title,
    }

    def __init__(self, db: Session) -> None:
        self._db = db

    def list(
        self,
        organization_id: UUID,
        *,
        pagination: PaginationParams,
        sort: SortParams,
        severity: AlertSeverity | None = None,
        status: AlertStatus | None = None,
    ) -> Page[dict[str, Any]]:
        stmt = select(Alert).where(
            Alert.organization_id == organization_id,
            Alert.alert_type == AlertType.ANOMALY,
        )
        if severity is not None:
            stmt = stmt.where(Alert.severity == severity)
        if status is not None:
            stmt = stmt.where(Alert.status == status)
        stmt = apply_sorting(stmt, Alert, sort, allowed=self.SORTABLE)
        rows, total = paginate(self._db, stmt, pagination)
        items = [
            {
                "id": str(a.id),
                "organization_id": str(a.organization_id),
                "severity": a.severity.value if hasattr(a.severity, "value") else str(a.severity),
                "status": a.status.value if hasattr(a.status, "value") else str(a.status),
                "title": a.title,
                "message": a.message,
                "metric_value": float(a.metric_value) if a.metric_value is not None else None,
                "threshold_value": float(a.threshold_value)
                if a.threshold_value is not None
                else None,
                "metadata": a.extra_metadata,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in rows
        ]
        return Page.from_parts(items, total=total, pagination=pagination)
