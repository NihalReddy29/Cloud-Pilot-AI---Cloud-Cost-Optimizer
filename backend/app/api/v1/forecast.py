"""
Cost forecasting API — train, evaluate, version, predict, list stored forecasts.
"""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.pagination import Page, PaginationParams, SortParams, pagination_deps, sort_deps
from app.core.exceptions import ConflictError, NotFoundError, ValidationAppError
from app.database.session import get_db
from app.dependencies.auth import AdminUser, CurrentUser
from app.schemas.forecast import (
    ForecastActivateRequest,
    ForecastModelInfo,
    ForecastPredictRequest,
    ForecastPredictResponse,
    ForecastTrainRequest,
    ForecastTrainResponse,
)
from app.services.forecast_analytics_service import ForecastAnalyticsService
from app.services.forecast_query_service import ForecastQueryService
from app.services.forecast_service import ForecastService

router = APIRouter()


def get_forecast_service(db: Session = Depends(get_db)) -> ForecastService:
    return ForecastService(db=db)


@router.get(
    "",
    response_model=Page[dict],
    summary="List stored forecasts",
)
def list_stored_forecasts(
    current_user: CurrentUser,
    pagination: PaginationParams = Depends(pagination_deps),
    sort: SortParams = Depends(sort_deps),
    min_cost: float | None = Query(None, ge=0),
    max_cost: float | None = Query(None, ge=0),
    db: Session = Depends(get_db),
) -> Page[dict]:
    return ForecastQueryService(db).list_forecasts(
        current_user.organization_id,
        pagination=pagination,
        sort=sort,
        min_cost=min_cost,
        max_cost=max_cost,
    )


@router.get(
    "/analytics",
    summary="Forecast workspace analytics",
    description="Historical daily cost, stored predictions, trend KPIs, and inventory cost breakdown.",
)
def forecast_analytics(
    current_user: CurrentUser,
    days: int = Query(90, ge=7, le=365, description="Historical lookback window in days"),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    return ForecastAnalyticsService(db).get_analytics(current_user.organization_id, days=days)


@router.post("/train", response_model=ForecastTrainResponse)
def train_forecast(
    body: ForecastTrainRequest,
    admin: AdminUser,
    service: ForecastService = Depends(get_forecast_service),
) -> ForecastTrainResponse:
    """Train XGBoost, evaluate on a temporal holdout, save + version the model."""
    frame = None
    if body.records:
        frame = service.load_frame_from_records(body.records)
    try:
        result = service.train(
            frame,
            version=body.version,
            activate=body.activate,
            notes=body.notes,
            created_by=admin.id,
            use_sample_if_empty=body.use_sample_data,
        )
    except FileExistsError as exc:
        raise ConflictError(str(exc)) from exc
    except ValueError as exc:
        raise ValidationAppError(str(exc)) from exc
    return ForecastTrainResponse(**result)


@router.post("/predict", response_model=ForecastPredictResponse)
def predict_forecast(
    body: ForecastPredictRequest,
    _user: CurrentUser,
    service: ForecastService = Depends(get_forecast_service),
) -> ForecastPredictResponse:
    """Return next-day cost forecasts with confidence intervals and scores."""
    frame = service.load_frame_from_records(body.records)
    try:
        result = service.predict(
            frame,
            version=body.version,
            confidence_levels=body.confidence_levels,
        )
    except FileNotFoundError as exc:
        raise NotFoundError(str(exc)) from exc
    except ValueError as exc:
        raise ValidationAppError(str(exc)) from exc
    return ForecastPredictResponse(**result)


@router.get("/models", response_model=list[ForecastModelInfo])
def list_forecast_models(
    _user: CurrentUser,
    service: ForecastService = Depends(get_forecast_service),
) -> list[ForecastModelInfo]:
    """List versioned forecasting artifacts and their holdout metrics."""
    return [ForecastModelInfo(**item) for item in service.list_models()]


@router.post("/models/activate")
def activate_forecast_model(
    body: ForecastActivateRequest,
    _admin: AdminUser,
    service: ForecastService = Depends(get_forecast_service),
) -> dict[str, object]:
    """Activate a previously saved forecasting version (rollback-friendly)."""
    try:
        return service.activate(body.version)
    except FileNotFoundError as exc:
        raise NotFoundError(str(exc)) from exc


@router.get("/evaluation")
def forecast_evaluation_guide(
    _user: CurrentUser,
    service: ForecastService = Depends(get_forecast_service),
) -> dict[str, object]:
    """Explain evaluation metrics for the active forecasting model."""
    active = None
    metrics: dict = {}
    for item in service.list_models():
        if item["active"]:
            active = item["version"]
            metrics = item.get("metrics") or {}
            break
    return {
        "active_version": active,
        "evaluation": ForecastService.explain_evaluation(metrics or {}),
    }


@router.get(
    "/{forecast_id}",
    summary="Get stored forecast",
)
def get_stored_forecast(
    forecast_id: UUID,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Must be declared after static paths so /models and /evaluation are not captured."""
    return ForecastQueryService(db).get_forecast(current_user.organization_id, forecast_id)
