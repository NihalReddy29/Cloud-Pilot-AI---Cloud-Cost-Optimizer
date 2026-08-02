"""XGBoost cost forecast prediction with confidence intervals."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from app.ml.forecasting.evaluator import prediction_interval
from app.ml.forecasting.registry import ForecastingRegistry
from app.ml.preprocessing.pipeline import transform_model_matrix


class ForecastPredictor:
    """
    Load the active (or specified) forecasting bundle and score new panels.
    """

    def __init__(
        self,
        bundle: dict[str, Any] | None = None,
        *,
        version: str | None = None,
        registry: ForecastingRegistry | None = None,
    ) -> None:
        self._registry = registry or ForecastingRegistry()
        self._bundle = bundle or self._registry.load(version)

    @property
    def version(self) -> str:
        return str(self._bundle.get("version", "unknown"))

    @property
    def residual_std(self) -> float:
        return float(self._bundle.get("residual_std", 0.0))

    @property
    def residual_mean(self) -> float:
        return float(self._bundle.get("residual_mean", 0.0))

    def predict(
        self,
        frame: pd.DataFrame,
        *,
        confidence_levels: list[float] | None = None,
    ) -> pd.DataFrame:
        """
        Return a dataframe with point forecasts and interval bounds.

        Columns: ``predicted_cost``, plus ``lower_{p}`` / ``upper_{p}`` for each
        confidence level (e.g. lower_95, upper_95), and ``confidence_score``.
        """
        model = self._bundle["model"]
        preprocessor = self._bundle["preprocessor"]
        feature_names: list[str] = list(self._bundle["feature_names"])
        levels = confidence_levels or list(self._bundle.get("confidence_levels") or [0.80, 0.95])

        # Keep daily_cost as a feature (next-day models were trained with it retained).
        X, _ = transform_model_matrix(
            preprocessor, frame, target_column="__forecast_keep_daily_cost__"
        )
        X = X.reindex(columns=feature_names, fill_value=0.0)
        y_hat = np.asarray(model.predict(X), dtype=float)
        y_hat = np.maximum(y_hat, 0.0)

        out = pd.DataFrame(index=frame.index if len(frame) == len(y_hat) else range(len(y_hat)))
        out["predicted_cost"] = y_hat

        # Confidence score: higher when residual_std is small relative to prediction
        # Mapped to (0, 1] for API consumers.
        scale = np.maximum(np.abs(y_hat), 1.0)
        relative_uncertainty = self.residual_std / scale
        out["confidence_score"] = np.clip(1.0 / (1.0 + relative_uncertainty), 0.0, 1.0)

        for level in levels:
            lower, upper = prediction_interval(
                y_hat,
                residual_std=self.residual_std,
                residual_mean=self.residual_mean,
                confidence=float(level),
            )
            pct = int(round(float(level) * 100))
            out[f"lower_{pct}"] = lower
            out[f"upper_{pct}"] = upper

        out["model_version"] = self.version
        out["residual_std"] = self.residual_std
        return out

    def predict_records(
        self,
        frame: pd.DataFrame,
        *,
        confidence_levels: list[float] | None = None,
    ) -> list[dict[str, Any]]:
        """JSON-serializable predictions aligned to input rows."""
        preds = self.predict(frame, confidence_levels=confidence_levels)
        records: list[dict[str, Any]] = []
        for i, row in enumerate(preds.to_dict(orient="records")):
            item = {
                k: (float(v) if isinstance(v, (float, np.floating, int, np.integer)) else v)
                for k, v in row.items()
            }
            # Attach useful identifiers when present
            if "recorded_at" in frame.columns:
                item["recorded_at"] = str(frame.iloc[min(i, len(frame) - 1)]["recorded_at"])
            if "resource_id" in frame.columns:
                item["resource_id"] = str(frame.iloc[min(i, len(frame) - 1)]["resource_id"])
            if "organization_id" in frame.columns:
                item["organization_id"] = str(frame.iloc[min(i, len(frame) - 1)]["organization_id"])
            records.append(item)
        return records
