"""Pydantic schemas for anomaly detection API."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class AnomalyTrainRequest(BaseModel):
    version: str | None = Field(default=None, pattern=r"^v\d+$")
    activate: bool = True
    notes: str | None = None
    use_sample_data: bool = True
    contamination: float | None = Field(
        default=None,
        ge=0.001,
        le=0.5,
        description="Expected outlier fraction (Isolation Forest contamination)",
    )
    records: list[dict[str, Any]] = Field(default_factory=list)


class AnomalyPredictRequest(BaseModel):
    version: str | None = Field(default=None, pattern=r"^v\d+$")
    store: bool = Field(
        default=False,
        description="When true, persist flagged anomalies as Alert rows",
    )
    organization_id: UUID | None = None
    records: list[dict[str, Any]] = Field(..., min_length=1)


class AnomalyActivateRequest(BaseModel):
    version: str = Field(..., pattern=r"^v\d+$")


class AnomalyTrainResponse(BaseModel):
    version: str
    artifact_path: str
    metrics: dict[str, Any]
    metrics_summary: str
    activated: bool
    model_registry_id: str | None = None
    score_threshold: float
    decision_offset: float
    contamination: float
    thresholds: dict[str, str]
    evaluation: dict[str, str]


class AnomalyPredictResponse(BaseModel):
    model_version: str
    n_scored: int
    n_anomalies: int
    score_threshold: float
    decision_offset: float
    predictions: list[dict[str, Any]]
    anomalies: list[dict[str, Any]]
    stored_alert_ids: list[str] = Field(default_factory=list)
    thresholds: dict[str, str]


class AnomalyModelInfo(BaseModel):
    version: str
    active: bool
    metadata: dict[str, Any]
    metrics: dict[str, Any]
    metrics_summary: str | None = None
