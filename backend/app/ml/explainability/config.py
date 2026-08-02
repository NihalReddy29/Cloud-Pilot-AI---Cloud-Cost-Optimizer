"""Explainable AI configuration (SHAP)."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class ExplainabilityConfig:
    """Limits and defaults for SHAP explanations."""

    # Background / explain row caps (TreeExplainer scales with rows × trees).
    max_background_rows: int = 64
    max_explain_rows: int = 32
    top_n_features: int = 12
    # Local plot instance index (0-based within the explained batch).
    default_local_index: int = 0
    random_state: int = 42

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
