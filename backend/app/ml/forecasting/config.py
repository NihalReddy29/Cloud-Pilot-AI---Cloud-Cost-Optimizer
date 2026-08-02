"""Cost forecasting configuration (XGBoost)."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class ForecastingConfig:
    """Hyperparameters and train/eval settings for cost forecasting."""

    version: str = "v1"
    test_size: float = 0.2
    random_state: int = 42
    # Minimum rows required after preprocessing
    min_train_rows: int = 30
    # Prediction interval z-scores (normal approx on residuals)
    confidence_levels: tuple[float, ...] = (0.80, 0.95)
    xgb_params: dict[str, Any] = field(
        default_factory=lambda: {
            "n_estimators": 200,
            "max_depth": 5,
            "learning_rate": 0.05,
            "subsample": 0.9,
            "colsample_bytree": 0.9,
            "reg_lambda": 1.0,
            "objective": "reg:squarederror",
            "n_jobs": 2,
            "random_state": 42,
        }
    )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
