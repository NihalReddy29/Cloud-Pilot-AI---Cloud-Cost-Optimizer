"""Isolation Forest anomaly detection configuration."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class AnomalyConfig:
    """Hyperparameters and threshold settings for cost anomaly detection."""

    version: str = "v1"
    test_size: float = 0.2
    random_state: int = 42
    min_train_rows: int = 30
    # Expected fraction of outliers in training (sklearn contamination).
    # Lower ⇒ stricter / fewer flagged points for a given score distribution.
    contamination: float = 0.05
    # Synthetic spike multiplier used only for holdout evaluation labels.
    eval_spike_multiplier: float = 8.0
    eval_spike_fraction: float = 0.1
    # Severity bands: how far below the decision threshold (more negative = worse).
    # decision_function: normal ≫ 0, anomalies ≪ 0; threshold ≈ model.offset_
    severity_medium_margin: float = 0.05
    severity_high_margin: float = 0.12
    severity_critical_margin: float = 0.25
    iforest_params: dict[str, Any] = field(
        default_factory=lambda: {
            "n_estimators": 200,
            "max_samples": "auto",
            "contamination": 0.05,
            "max_features": 1.0,
            "bootstrap": False,
            "n_jobs": 2,
            "random_state": 42,
        }
    )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
