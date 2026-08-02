"""Pydantic schemas for cost forecasting API."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ForecastTrainRequest(BaseModel):
    """Train a new XGBoost cost forecasting model."""

    version: str | None = Field(
        default=None,
        description="Optional version label (vN). Auto-increments when omitted.",
        pattern=r"^v\d+$",
    )
    activate: bool = Field(default=True, description="Mark this version ACTIVE after save")
    notes: str | None = None
    use_sample_data: bool = Field(
        default=True,
        description="When records are empty, train on synthetic FinOps panel data",
    )
    records: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Optional panel rows (recorded_at, daily_cost, …)",
    )


class ForecastPredictRequest(BaseModel):
    """Score a cost panel with the active (or specified) model."""

    version: str | None = Field(default=None, pattern=r"^v\d+$")
    confidence_levels: list[float] = Field(default_factory=lambda: [0.80, 0.95])
    records: list[dict[str, Any]] = Field(
        ...,
        min_length=1,
        description="Panel rows to score (must include recorded_at + daily_cost)",
    )


class ForecastActivateRequest(BaseModel):
    version: str = Field(..., pattern=r"^v\d+$")


class ForecastTrainResponse(BaseModel):
    version: str
    artifact_path: str
    metrics: dict[str, Any]
    metrics_summary: str
    activated: bool
    model_registry_id: str | None = None
    evaluation: dict[str, str]


class ForecastPredictResponse(BaseModel):
    model_version: str
    n_predictions: int
    residual_std: float
    residual_mean: float
    predictions: list[dict[str, Any]]
    confidence_explanation: str


class ForecastModelInfo(BaseModel):
    version: str
    active: bool
    metadata: dict[str, Any]
    metrics: dict[str, Any]
    metrics_summary: str | None = None
