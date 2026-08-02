"""
Explainable AI API — SHAP for forecasts and recommendations.

Endpoints:
- POST /api/v1/explain/forecast
- POST /api/v1/explain/recommendations
- GET  /api/v1/explain/{explanation_id}
- GET  /api/v1/explain
- GET  /api/v1/explain/feature-importance/{model_type}
- GET  /api/v1/explain/{explanation_id}/visualizations/{kind}
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.dependencies.auth import CurrentUser
from app.schemas.explainability import (
    ExplainForecastRequest,
    ExplainRecommendationRequest,
)
from app.services.explainability_service import ExplainabilityService

router = APIRouter()


def get_explainability_service(db: Session = Depends(get_db)) -> ExplainabilityService:
    return ExplainabilityService(db=db)


@router.post("/forecast")
def explain_forecast(
    body: ExplainForecastRequest,
    _user: CurrentUser,
    service: ExplainabilityService = Depends(get_explainability_service),
) -> dict[str, object]:
    """Generate SHAP explanations for the active (or specified) forecast model."""
    frame = None
    if body.records:
        frame = service.load_frame_from_records(body.records)
    try:
        return service.explain_forecast(
            frame,
            version=body.version,
            local_index=body.local_index,
            store=body.store,
            forecast_id=body.forecast_id,
            use_sample_if_empty=body.use_sample_data,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except (ValueError, ImportError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/recommendations")
def explain_recommendations(
    body: ExplainRecommendationRequest,
    _user: CurrentUser,
    service: ExplainabilityService = Depends(get_explainability_service),
) -> dict[str, object]:
    """Generate SHAP explanations for the active Random Forest recommendation model."""
    frame = None
    if body.records:
        frame = service.load_frame_from_records(body.records)
    try:
        return service.explain_recommendation(
            frame,
            version=body.version,
            local_index=body.local_index,
            store=body.store,
            recommendation_id=body.recommendation_id,
            use_sample_if_empty=body.use_sample_data,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except (ValueError, ImportError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/feature-importance/{model_type}")
def get_feature_importance(
    model_type: str,
    _user: CurrentUser,
    version: str | None = None,
    store: bool = False,
    service: ExplainabilityService = Depends(get_explainability_service),
) -> dict[str, object]:
    """Return SHAP mean(|value|) feature importance for forecasting or recommendation."""
    try:
        return service.feature_importance(model_type, version=version, store=store)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except (ValueError, ImportError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("")
def list_explanations(
    _user: CurrentUser,
    model_type: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    service: ExplainabilityService = Depends(get_explainability_service),
) -> dict[str, object]:
    items = service.list_explanations(model_type=model_type, limit=limit)
    return {"count": len(items), "explanations": items}


@router.get("/{explanation_id}")
def get_explanation(
    explanation_id: str,
    _user: CurrentUser,
    service: ExplainabilityService = Depends(get_explainability_service),
) -> dict[str, object]:
    try:
        return service.get_explanation(explanation_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/{explanation_id}/visualizations/{kind}")
def get_visualization(
    explanation_id: str,
    kind: str,
    _user: CurrentUser,
    service: ExplainabilityService = Depends(get_explainability_service),
) -> FileResponse:
    """
    Download a SHAP plot PNG.

    ``kind``: ``global`` | ``local`` | ``waterfall`` | ``global_importance`` | ``local_explanation``
    """
    try:
        path = service.visualization_path(explanation_id, kind)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return FileResponse(path, media_type="image/png", filename=path.name)
