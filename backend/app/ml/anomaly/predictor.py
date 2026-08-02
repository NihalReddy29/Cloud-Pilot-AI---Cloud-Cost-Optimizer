"""Isolation Forest anomaly prediction with severity bands."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from app.ml.anomaly.evaluator import decision_to_anomaly_score
from app.ml.anomaly.registry import AnomalyRegistry
from app.ml.preprocessing.pipeline import transform_model_matrix
from app.models.enums import AlertSeverity


class AnomalyPredictor:
    """Load the active (or specified) anomaly bundle and score new panels."""

    def __init__(
        self,
        bundle: dict[str, Any] | None = None,
        *,
        version: str | None = None,
        registry: AnomalyRegistry | None = None,
    ) -> None:
        self._registry = registry or AnomalyRegistry()
        self._bundle = bundle or self._registry.load(version)

    @property
    def version(self) -> str:
        return str(self._bundle.get("version", "unknown"))

    @property
    def score_threshold(self) -> float:
        return float(self._bundle.get("score_threshold", 0.5))

    @property
    def decision_offset(self) -> float:
        return float(self._bundle.get("decision_offset", 0.0))

    def _severity(self, decision: float, config: dict[str, Any]) -> str:
        """Map decision_function value to AlertSeverity (below offset = anomalous)."""
        margin = self.decision_offset - decision  # positive when anomalous
        if margin <= 0:
            return AlertSeverity.LOW.value  # not anomalous; unused for storage
        if margin >= float(config.get("severity_critical_margin", 0.25)):
            return AlertSeverity.CRITICAL.value
        if margin >= float(config.get("severity_high_margin", 0.12)):
            return AlertSeverity.HIGH.value
        if margin >= float(config.get("severity_medium_margin", 0.05)):
            return AlertSeverity.MEDIUM.value
        return AlertSeverity.LOW.value

    def predict(self, frame: pd.DataFrame) -> pd.DataFrame:
        """
        Return anomaly flags, scores, and severity.

        Columns: ``is_anomaly``, ``anomaly_score``, ``decision_score``,
        ``severity``, ``score_threshold``, ``model_version``.
        """
        model = self._bundle["model"]
        preprocessor = self._bundle["preprocessor"]
        feature_names: list[str] = list(self._bundle["feature_names"])
        config = dict(self._bundle.get("config") or {})

        X, _ = transform_model_matrix(
            preprocessor, frame, target_column="__anomaly_keep_daily_cost__"
        )
        X = X.reindex(columns=feature_names, fill_value=0.0)

        raw = model.predict(X)
        decisions = np.asarray(model.decision_function(X), dtype=float)
        scores = decision_to_anomaly_score(decisions)
        is_anomaly = raw == -1

        out = pd.DataFrame(index=range(len(scores)))
        out["is_anomaly"] = is_anomaly
        out["anomaly_score"] = scores
        out["decision_score"] = decisions
        out["severity"] = [
            self._severity(float(d), config) if flag else None
            for d, flag in zip(decisions, is_anomaly, strict=True)
        ]
        out["score_threshold"] = self.score_threshold
        out["decision_offset"] = self.decision_offset
        out["model_version"] = self.version
        return out

    def predict_records(self, frame: pd.DataFrame) -> list[dict[str, Any]]:
        preds = self.predict(frame)
        records: list[dict[str, Any]] = []
        n = min(len(preds), len(frame))
        for i in range(n):
            row = preds.iloc[i].to_dict()
            item: dict[str, Any] = {}
            for k, v in row.items():
                if isinstance(v, (float, np.floating)):
                    item[k] = float(v)
                elif isinstance(v, (bool, np.bool_)):
                    item[k] = bool(v)
                elif v is None or (isinstance(v, float) and np.isnan(v)):
                    item[k] = None
                else:
                    item[k] = v
            if "recorded_at" in frame.columns:
                item["recorded_at"] = str(frame.iloc[i]["recorded_at"])
            if "resource_id" in frame.columns:
                item["resource_id"] = str(frame.iloc[i]["resource_id"])
            if "organization_id" in frame.columns:
                item["organization_id"] = str(frame.iloc[i]["organization_id"])
            if "daily_cost" in frame.columns:
                cost = frame.iloc[i]["daily_cost"]
                item["daily_cost"] = float(cost) if pd.notna(cost) else None
            records.append(item)
        return records
