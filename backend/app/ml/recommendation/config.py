"""Random Forest recommendation configuration."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class RecommendationConfig:
    """Hyperparameters for action classification + savings regression."""

    version: str = "v1"
    test_size: float = 0.2
    random_state: int = 42
    min_train_rows: int = 40
    # Minimum predicted class probability to surface a recommendation.
    confidence_floor: float = 0.35
    top_n_features: int = 15
    clf_params: dict[str, Any] = field(
        default_factory=lambda: {
            "n_estimators": 200,
            "max_depth": 12,
            "min_samples_leaf": 2,
            "class_weight": "balanced",
            "n_jobs": 2,
            "random_state": 42,
        }
    )
    reg_params: dict[str, Any] = field(
        default_factory=lambda: {
            "n_estimators": 200,
            "max_depth": 10,
            "min_samples_leaf": 2,
            "n_jobs": 2,
            "random_state": 42,
        }
    )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
