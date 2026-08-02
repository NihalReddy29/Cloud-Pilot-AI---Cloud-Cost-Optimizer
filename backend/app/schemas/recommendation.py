"""Pydantic schemas for recommendation API."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class RecommendationTrainRequest(BaseModel):
    version: str | None = Field(default=None, pattern=r"^v\d+$")
    activate: bool = True
    notes: str | None = None
    use_sample_data: bool = True
    records: list[dict[str, Any]] = Field(default_factory=list)


class RecommendationPredictRequest(BaseModel):
    version: str | None = Field(default=None, pattern=r"^v\d+$")
    store: bool = False
    organization_id: UUID | None = None
    min_confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    records: list[dict[str, Any]] = Field(..., min_length=1)


class RecommendationActivateRequest(BaseModel):
    version: str = Field(..., pattern=r"^v\d+$")


class RecommendationTrainResponse(BaseModel):
    version: str
    artifact_path: str
    metrics: dict[str, Any]
    metrics_summary: str
    activated: bool
    model_registry_id: str | None = None
    feature_importance: list[dict[str, Any]]
    feature_importance_explanation: dict[str, str]
    evaluation: dict[str, str]
    classes: list[str]


class RecommendationPredictResponse(BaseModel):
    model_version: str
    n_scored: int
    n_surfaced: int
    confidence_floor: float
    predictions: list[dict[str, Any]]
    recommendations: list[dict[str, Any]]
    stored_ids: list[str] = Field(default_factory=list)
    feature_importance: list[dict[str, Any]]
    feature_importance_explanation: dict[str, str]


class RecommendationModelInfo(BaseModel):
    version: str
    active: bool
    metadata: dict[str, Any]
    metrics: dict[str, Any]
    metrics_summary: str | None = None
    feature_importance: list[dict[str, Any]] = Field(default_factory=list)
