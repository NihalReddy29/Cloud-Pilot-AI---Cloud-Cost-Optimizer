"""Pydantic schemas for the unified Model Registry API."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ModelActivateRequest(BaseModel):
    version: str = Field(..., pattern=r"^v\d+$")


class ModelRegisterRequest(BaseModel):
    name: str = Field(..., pattern=r"^(forecasting|anomaly|recommendation)$")
    version: str = Field(..., pattern=r"^v\d+$")
    algorithm: str
    artifact_path: str
    metrics: dict[str, Any] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)
    notes: str | None = None
    activate: bool = True


class ModelVersionInfo(BaseModel):
    name: str
    version: str
    algorithm: str | None = None
    status: str
    active: bool | None = None
    artifact_path: str | None = None
    metrics: dict[str, Any] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)
    id: str | None = None
    training_notes: str | None = None
    trained_at: str | None = None
    activated_at: str | None = None
    source: str | None = None
