"""Dashboard REST API."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.dependencies.auth import CurrentUser
from app.services.dashboard_service import DashboardService

router = APIRouter()


@router.get(
    "/summary",
    summary="Dashboard summary",
    description="Organization KPIs: cost, resources, anomalies, recommendations, latest forecast.",
)
def dashboard_summary(
    current_user: CurrentUser,
    use_cache: bool = Query(True, description="Read through Redis dashboard cache when available"),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    service = DashboardService(db)
    return service.get_summary(current_user.organization_id, use_cache=use_cache)
