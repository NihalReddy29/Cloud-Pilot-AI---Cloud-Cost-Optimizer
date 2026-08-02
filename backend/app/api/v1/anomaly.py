"""
Anomaly detection API — Isolation Forest train, predict, store, thresholds.

Endpoints:
- POST /api/v1/anomalies/train
- POST /api/v1/anomalies/predict
- GET  /api/v1/anomalies
- GET  /api/v1/anomalies/models
- POST /api/v1/anomalies/models/activate
- GET  /api/v1/anomalies/thresholds
- GET  /api/v1/anomalies/evaluation
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.pagination import Page, PaginationParams, SortParams, pagination_deps, sort_deps
from app.database.session import get_db
from app.dependencies.auth import AdminUser, CurrentUser
from app.models.enums import AlertSeverity, AlertStatus
from app.schemas.anomaly import (
    AnomalyActivateRequest,
    AnomalyModelInfo,
    AnomalyPredictRequest,
    AnomalyPredictResponse,
    AnomalyTrainRequest,
    AnomalyTrainResponse,
)
from app.services.anomaly_service import AnomalyService
from app.services.list_query_service import AnomalyQueryService

router = APIRouter()


def get_anomaly_service(db: Session = Depends(get_db)) -> AnomalyService:
    return AnomalyService(db=db)


@router.post("/train", response_model=AnomalyTrainResponse)
def train_anomaly(
    body: AnomalyTrainRequest,
    admin: AdminUser,
    service: AnomalyService = Depends(get_anomaly_service),
) -> AnomalyTrainResponse:
    """Train Isolation Forest, evaluate on spiked holdout, save + version."""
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
            contamination=body.contamination,
        )
    except FileExistsError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return AnomalyTrainResponse(**result)


@router.post("/predict", response_model=AnomalyPredictResponse)
def predict_anomalies(
    body: AnomalyPredictRequest,
    _user: CurrentUser,
    service: AnomalyService = Depends(get_anomaly_service),
) -> AnomalyPredictResponse:
    """Score a cost panel; optionally persist anomalies as alerts."""
    frame = service.load_frame_from_records(body.records)
    try:
        result = service.predict(
            frame,
            version=body.version,
            store=body.store,
            organization_id=body.organization_id,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return AnomalyPredictResponse(**result)


@router.get(
    "",
    response_model=Page[dict],
    summary="List stored anomaly alerts",
)
def list_anomalies(
    current_user: CurrentUser,
    pagination: PaginationParams = Depends(pagination_deps),
    sort: SortParams = Depends(sort_deps),
    severity: AlertSeverity | None = Query(None),
    status_filter: AlertStatus | None = Query(None, alias="status"),
    db: Session = Depends(get_db),
) -> Page[dict]:
    """List stored anomaly alerts with pagination, filtering, and sorting."""
    return AnomalyQueryService(db).list(
        current_user.organization_id,
        pagination=pagination,
        sort=sort,
        severity=severity,
        status=status_filter,
    )


@router.get("/models", response_model=list[AnomalyModelInfo])
def list_anomaly_models(
    _user: CurrentUser,
    service: AnomalyService = Depends(get_anomaly_service),
) -> list[AnomalyModelInfo]:
    return [AnomalyModelInfo(**item) for item in service.list_models()]


@router.post("/models/activate")
def activate_anomaly_model(
    body: AnomalyActivateRequest,
    _admin: AdminUser,
    service: AnomalyService = Depends(get_anomaly_service),
) -> dict[str, object]:
    try:
        return service.activate(body.version)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/thresholds")
def anomaly_thresholds(
    _user: CurrentUser,
    service: AnomalyService = Depends(get_anomaly_service),
) -> dict[str, object]:
    """Explain contamination, decision offset, score threshold, and severity bands."""
    return service.thresholds_guide()


@router.get("/evaluation")
def anomaly_evaluation_guide(
    _user: CurrentUser,
    service: AnomalyService = Depends(get_anomaly_service),
) -> dict[str, object]:
    active = None
    metrics: dict = {}
    for item in service.list_models():
        if item["active"]:
            active = item["version"]
            metrics = item.get("metrics") or {}
            break
    return {
        "active_version": active,
        "evaluation": AnomalyService.explain_evaluation(metrics or {}),
    }
