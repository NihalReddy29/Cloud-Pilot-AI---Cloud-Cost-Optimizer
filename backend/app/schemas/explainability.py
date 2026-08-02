"""Pydantic schemas for Explainable AI (SHAP) API."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class ExplainForecastRequest(BaseModel):
    version: str | None = Field(default=None, pattern=r"^v\d+$")
    local_index: int = Field(default=0, ge=0)
    store: bool = True
    forecast_id: UUID | None = Field(
        default=None,
        description="Optional Forecast row to embed the SHAP payload into features_snapshot",
    )
    use_sample_data: bool = True
    records: list[dict[str, Any]] = Field(default_factory=list)


class ExplainRecommendationRequest(BaseModel):
    version: str | None = Field(default=None, pattern=r"^v\d+$")
    local_index: int = Field(default=0, ge=0)
    store: bool = True
    recommendation_id: UUID | None = Field(
        default=None,
        description="Optional Recommendation row to embed SHAP into explanation JSONB",
    )
    use_sample_data: bool = True
    records: list[dict[str, Any]] = Field(default_factory=list)


class FeatureImportanceRequest(BaseModel):
    model_type: str = Field(..., pattern=r"^(forecasting|recommendation)$")
    version: str | None = Field(default=None, pattern=r"^v\d+$")
    store: bool = False
    use_sample_data: bool = True
    records: list[dict[str, Any]] = Field(default_factory=list)
