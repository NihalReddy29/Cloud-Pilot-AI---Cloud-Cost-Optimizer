"""Random Forest recommendation prediction with class probabilities."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from app.ml.preprocessing.pipeline import transform_model_matrix
from app.ml.recommendation.labels import (
    ACTION_DESCRIPTIONS,
    ACTION_TITLES,
    ACTION_TO_CATEGORY,
)
from app.ml.recommendation.registry import RecommendationRegistry


class RecommendationPredictor:
    """Load the active (or specified) recommendation bundle and score panels."""

    def __init__(
        self,
        bundle: dict[str, Any] | None = None,
        *,
        version: str | None = None,
        registry: RecommendationRegistry | None = None,
    ) -> None:
        self._registry = registry or RecommendationRegistry()
        self._bundle = bundle or self._registry.load(version)

    @property
    def version(self) -> str:
        return str(self._bundle.get("version", "unknown"))

    @property
    def class_names(self) -> list[str]:
        return list(self._bundle.get("class_names") or [])

    @property
    def feature_importance(self) -> list[dict[str, Any]]:
        return list(self._bundle.get("feature_importance") or [])

    @property
    def confidence_floor(self) -> float:
        cfg = self._bundle.get("config") or {}
        return float(cfg.get("confidence_floor", 0.35))

    def predict(self, frame: pd.DataFrame) -> pd.DataFrame:
        """
        Return predicted action, class probabilities, and estimated monthly savings.
        """
        classifier = self._bundle["classifier"]
        regressor = self._bundle["regressor"]
        preprocessor = self._bundle["preprocessor"]
        feature_names: list[str] = list(self._bundle["feature_names"])
        classes = list(classifier.classes_)

        X, _ = transform_model_matrix(preprocessor, frame, target_column="__rec_keep_daily_cost__")
        X = X.reindex(columns=feature_names, fill_value=0.0)

        actions = classifier.predict(X)
        proba = classifier.predict_proba(X)
        savings = np.maximum(regressor.predict(X), 0.0)

        out = pd.DataFrame(index=range(len(actions)))
        out["action"] = actions
        out["category"] = [ACTION_TO_CATEGORY[str(a)].value for a in actions]
        out["title"] = [ACTION_TITLES.get(str(a), str(a)) for a in actions]
        out["description"] = [ACTION_DESCRIPTIONS.get(str(a), "") for a in actions]
        out["estimated_monthly_savings"] = savings
        out["confidence"] = proba.max(axis=1)
        out["model_version"] = self.version
        out["above_confidence_floor"] = out["confidence"] >= self.confidence_floor

        for i, cls in enumerate(classes):
            out[f"proba_{cls}"] = proba[:, i]

        return out

    def predict_records(self, frame: pd.DataFrame) -> list[dict[str, Any]]:
        preds = self.predict(frame)
        classes = self.class_names or [
            c.replace("proba_", "") for c in preds.columns if c.startswith("proba_")
        ]
        records: list[dict[str, Any]] = []
        n = min(len(preds), len(frame))
        for i in range(n):
            row = preds.iloc[i]
            probabilities = {
                cls: float(row.get(f"proba_{cls}", 0.0))
                for cls in classes
                if f"proba_{cls}" in preds.columns
            }
            item: dict[str, Any] = {
                "action": str(row["action"]),
                "category": str(row["category"]),
                "title": str(row["title"]),
                "description": str(row["description"]),
                "estimated_monthly_savings": float(row["estimated_monthly_savings"]),
                "confidence": float(row["confidence"]),
                "above_confidence_floor": bool(row["above_confidence_floor"]),
                "probabilities": probabilities,
                "model_version": self.version,
            }
            if "recorded_at" in frame.columns:
                item["recorded_at"] = str(frame.iloc[i]["recorded_at"])
            if "resource_id" in frame.columns:
                item["resource_id"] = str(frame.iloc[i]["resource_id"])
            if "organization_id" in frame.columns:
                item["organization_id"] = str(frame.iloc[i]["organization_id"])
            if "daily_cost" in frame.columns:
                cost = frame.iloc[i]["daily_cost"]
                item["daily_cost"] = float(cost) if pd.notna(cost) else None
                if item["daily_cost"] is not None:
                    item["current_monthly_cost"] = float(item["daily_cost"] * 30.0)
            records.append(item)
        return records
