"""
Recommendation API — Random Forest actions, probabilities, savings, importance.

Endpoints:
- POST /api/v1/recommendations/train
- POST /api/v1/recommendations/predict
- GET  /api/v1/recommendations
- GET  /api/v1/recommendations/models
- POST /api/v1/recommendations/models/activate
- GET  /api/v1/recommendations/feature-importance
- GET  /api/v1/recommendations/evaluation
"""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.pagination import Page, PaginationParams, SortParams, pagination_deps, sort_deps
from app.database.session import get_db
from app.dependencies.auth import AdminUser, CurrentUser
from app.models.enums import RecommendationCategory, RecommendationStatus
from app.schemas.recommendation import (
    RecommendationActivateRequest,
    RecommendationModelInfo,
    RecommendationPredictRequest,
    RecommendationPredictResponse,
    RecommendationTrainRequest,
    RecommendationTrainResponse,
)
from app.services.list_query_service import RecommendationQueryService
from app.services.recommendation_service import RecommendationService

router = APIRouter()


def get_recommendation_service(db: Session = Depends(get_db)) -> RecommendationService:
    return RecommendationService(db=db)


@router.post("/train", response_model=RecommendationTrainResponse)
def train_recommendations(
    body: RecommendationTrainRequest,
    admin: AdminUser,
    service: RecommendationService = Depends(get_recommendation_service),
) -> RecommendationTrainResponse:
    """Train RF classifier + savings regressor; return metrics and feature importance."""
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
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return RecommendationTrainResponse(**result)


@router.post("/predict", response_model=RecommendationPredictResponse)
def predict_recommendations(
    body: RecommendationPredictRequest,
    _user: CurrentUser,
    service: RecommendationService = Depends(get_recommendation_service),
) -> RecommendationPredictResponse:
    """Predict action + probabilities + estimated savings; optionally persist."""
    frame = service.load_frame_from_records(body.records)
    try:
        result = service.predict(
            frame,
            version=body.version,
            store=body.store,
            organization_id=body.organization_id,
            min_confidence=body.min_confidence,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return RecommendationPredictResponse(**result)


@router.get(
    "",
    response_model=Page[dict],
    summary="List stored recommendations",
)
def list_recommendations(
    current_user: CurrentUser,
    pagination: PaginationParams = Depends(pagination_deps),
    sort: SortParams = Depends(sort_deps),
    category: RecommendationCategory | None = Query(None),
    status_filter: RecommendationStatus | None = Query(None, alias="status"),
    cloud_resource_id: UUID | None = Query(None, description="Filter by linked cloud resource"),
    db: Session = Depends(get_db),
) -> Page[dict]:
    return RecommendationQueryService(db).list(
        current_user.organization_id,
        pagination=pagination,
        sort=sort,
        category=category,
        status=status_filter,
        cloud_resource_id=cloud_resource_id,
    )


@router.get("/models", response_model=list[RecommendationModelInfo])
def list_recommendation_models(
    _user: CurrentUser,
    service: RecommendationService = Depends(get_recommendation_service),
) -> list[RecommendationModelInfo]:
    return [RecommendationModelInfo(**item) for item in service.list_models()]


@router.post("/models/activate")
def activate_recommendation_model(
    body: RecommendationActivateRequest,
    _admin: AdminUser,
    service: RecommendationService = Depends(get_recommendation_service),
) -> dict[str, object]:
    try:
        return service.activate(body.version)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/feature-importance")
def recommendation_feature_importance(
    _user: CurrentUser,
    version: str | None = None,
    service: RecommendationService = Depends(get_recommendation_service),
) -> dict[str, object]:
    """Explain Random Forest feature importance for the active (or specified) model."""
    return service.feature_importance_guide(version=version)


@router.get("/evaluation")
def recommendation_evaluation_guide(
    _user: CurrentUser,
    service: RecommendationService = Depends(get_recommendation_service),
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
        "evaluation": RecommendationService.explain_evaluation(metrics or {}),
    }
