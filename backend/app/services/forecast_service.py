"""
Cost forecasting prediction service.

Orchestrates train → evaluate → versioned save → predict with confidence metrics.
Optionally mirrors artifacts into the ``model_registry`` table.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Any
from uuid import UUID

import pandas as pd
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.ml.forecasting.config import ForecastingConfig
from app.ml.forecasting.evaluator import summarize_metrics
from app.ml.forecasting.predictor import ForecastPredictor
from app.ml.forecasting.registry import ForecastingRegistry
from app.ml.forecasting.trainer import train_forecast_model
from app.ml.preprocessing.sample_data import make_cost_dataframe
from app.models.enums import ModelName
from app.services.model_registry_service import FAMILY_ALGORITHMS, ModelRegistryService

logger = get_logger(__name__)


class ForecastService:
    """Application service exposing forecasting train / predict / registry ops."""

    def __init__(
        self,
        db: Session | None = None,
        *,
        registry: ForecastingRegistry | None = None,
        model_registry: ModelRegistryService | None = None,
    ) -> None:
        self._db = db
        self._registry = registry or ForecastingRegistry()
        self._models = model_registry or ModelRegistryService(
            db=db,
            artifact_root=self._registry.root.parent,
        )

    def train(
        self,
        frame: pd.DataFrame | None = None,
        *,
        version: str | None = None,
        activate: bool = True,
        notes: str | None = None,
        config: ForecastingConfig | None = None,
        created_by: UUID | None = None,
        use_sample_if_empty: bool = True,
    ) -> dict[str, Any]:
        """
        Train XGBoost, evaluate on a temporal holdout, save + version the bundle.

        When ``frame`` is omitted and ``use_sample_if_empty``, trains on synthetic
        FinOps panel data (useful for local demos / CI).
        """
        if frame is None or frame.empty:
            if not use_sample_if_empty:
                raise ValueError("Training frame is required")
            frame = make_cost_dataframe(n_days=60, n_resources=3, seed=42)
            notes = notes or "Trained on synthetic sample panel"

        cfg = config or ForecastingConfig()
        if version is not None:
            cfg = replace(cfg, version=version)
        elif config is None:
            cfg = replace(cfg, version=self._registry.next_version())

        result = train_forecast_model(frame, config=cfg)
        # Refuse overwrite before writing Joblib
        self._models.ensure_writable(ModelName.FORECASTING, cfg.version)
        path = self._registry.save(result, version=cfg.version, activate=activate, notes=notes)

        registered = self._models.register(
            name=ModelName.FORECASTING,
            version=cfg.version,
            algorithm=FAMILY_ALGORITHMS[ModelName.FORECASTING],
            artifact_path_str=str(path / "model.joblib"),
            metrics=result.metrics,
            metadata={"family": "forecasting", "framework": "xgboost", "notes": notes},
            notes=notes,
            activate=activate,
            created_by=created_by,
        )
        registry_id = registered.get("id")

        logger.info(
            "Forecast model trained",
            extra={"version": cfg.version, "metrics": summarize_metrics(result.metrics)},
        )
        return {
            "version": cfg.version,
            "artifact_path": str(path),
            "metrics": result.metrics,
            "metrics_summary": summarize_metrics(result.metrics),
            "activated": activate,
            "model_registry_id": str(registry_id) if registry_id else None,
            "evaluation": self.explain_evaluation(result.metrics),
        }

    def predict(
        self,
        frame: pd.DataFrame,
        *,
        version: str | None = None,
        confidence_levels: list[float] | None = None,
    ) -> dict[str, Any]:
        """Score a cost panel and return point forecasts + confidence metrics."""
        if frame is None or frame.empty:
            raise ValueError("Prediction frame is required")
        predictor = ForecastPredictor(version=version, registry=self._registry)
        records = predictor.predict_records(frame, confidence_levels=confidence_levels)
        return {
            "model_version": predictor.version,
            "n_predictions": len(records),
            "residual_std": predictor.residual_std,
            "residual_mean": predictor.residual_mean,
            "predictions": records,
            "confidence_explanation": (
                "confidence_score ∈ (0,1] shrinks as residual_std grows relative to "
                "the point forecast; lower_*/upper_* are residual-based prediction "
                "intervals (±z·σ) clipped at $0."
            ),
        }

    def list_models(self) -> list[dict[str, Any]]:
        active = self._registry.get_active_version()
        items: list[dict[str, Any]] = []
        for version in self._registry.list_versions():
            meta = self._registry.read_metadata(version)
            metrics = self._registry.read_metrics(version)
            items.append(
                {
                    "version": version,
                    "active": version == active,
                    "metadata": meta,
                    "metrics": metrics,
                    "metrics_summary": summarize_metrics(metrics) if metrics else None,
                }
            )
        return items

    def activate(self, version: str) -> dict[str, Any]:
        return self._models.activate(ModelName.FORECASTING, version)

    def health(self) -> dict[str, Any]:
        active = self._registry.get_active_version()
        ready = (
            active is not None and (self._registry.version_dir(active) / "model.joblib").exists()
        )
        metrics = self._registry.read_metrics(active) if active else {}
        return {
            "status": "ok" if ready else "not_ready",
            "component": "ml_forecasting",
            "algorithm": "xgboost_regressor",
            "active_version": active,
            "versions": self._registry.list_versions(),
            "artifact_root": str(self._registry.root),
            "metrics_summary": summarize_metrics(metrics) if metrics else None,
        }

    @staticmethod
    def explain_evaluation(metrics: dict[str, Any]) -> dict[str, str]:
        """Human-readable interpretation of holdout metrics (API / docs)."""
        return {
            "split": (
                "Temporal holdout: last test_size fraction of rows by recorded_at "
                "(no shuffle) so future days are never used to train the past."
            ),
            "target": (
                "Next-day daily_cost within each org/resource entity, computed "
                "inside each temporal fold after cleaning (no holdout label leakage). "
                "Lag features use day-t cost only."
            ),
            "mae": (
                f"Mean Absolute Error = {metrics.get('mae', 'n/a')} USD — "
                "average absolute miss; easiest FinOps budget interpretation."
            ),
            "rmse": (
                f"Root Mean Squared Error = {metrics.get('rmse', 'n/a')} USD — "
                "penalizes large spike misses harder than MAE."
            ),
            "mape": (
                f"Mean Absolute Percentage Error = {metrics.get('mape', 'n/a')} — "
                "scale-free error on |actual| ≥ $1 (avoids free-tier division blow-ups)."
            ),
            "r2": (
                f"R² = {metrics.get('r2', 'n/a')} — fraction of variance explained "
                "versus predicting the mean cost on the holdout window."
            ),
            "residuals": (
                f"residual_mean={metrics.get('residual_mean', 0)}, "
                f"residual_std={metrics.get('residual_std', 0)} — used to build "
                "normal-approximation prediction intervals at inference."
            ),
            "train_vs_test": (
                f"train_mae={metrics.get('train_mae', 'n/a')} vs "
                f"test MAE={metrics.get('mae', 'n/a')} — large gaps signal overfitting."
            ),
        }

    def load_frame_from_records(self, records: list[dict[str, Any]]) -> pd.DataFrame:
        frame = pd.DataFrame(records)
        if "recorded_at" in frame.columns:
            frame["recorded_at"] = pd.to_datetime(frame["recorded_at"], utc=True)
        return frame

    def load_frame_from_csv(self, path: str | Path) -> pd.DataFrame:
        frame = pd.read_csv(path)
        if "recorded_at" in frame.columns:
            frame["recorded_at"] = pd.to_datetime(frame["recorded_at"], utc=True)
        return frame
