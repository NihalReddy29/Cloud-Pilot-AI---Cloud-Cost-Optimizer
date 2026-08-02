"""
End-to-end FinOps preprocessing pipeline.

Step order (important):

1. Clean          — dtypes, dedupe, sort (enables causal lags)
2. Feature eng.   — lags/rolling need sorted unclean-NaN numerics
3. Outliers       — winsorize raw + engineered numerics using train bounds
4. Missing values — impute remaining NaNs with train statistics
5. Encoding       — one-hot categoricals
6. Scaling        — standardize numerics for model-agnostic features

Dropping identifier / timestamp columns happens at the end so intermediate
steps can use them for grouping.
"""

from __future__ import annotations

from typing import Any

import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.pipeline import Pipeline

from app.ml.preprocessing.cleaning import DataCleaner
from app.ml.preprocessing.config import (
    DEFAULT_CATEGORICAL_FEATURES,
    TARGET_COLUMN,
    PreprocessingConfig,
)
from app.ml.preprocessing.encoding import CategoricalEncoder
from app.ml.preprocessing.feature_engineering import FeatureEngineer
from app.ml.preprocessing.missing_values import MissingValueHandler
from app.ml.preprocessing.outliers import OutlierHandler
from app.ml.preprocessing.scaling import FeatureScaler

DROP_AFTER_TRANSFORM = (
    "recorded_at",
    "organization_id",
    "resource_id",
    "organization_slug",
)


class ColumnDropper(BaseEstimator, TransformerMixin):
    """Drop identifier / timestamp columns after feature construction."""

    def __init__(self, columns: tuple[str, ...] | None = None) -> None:
        self.columns = columns or DROP_AFTER_TRANSFORM

    def fit(self, X: pd.DataFrame, y: Any = None) -> ColumnDropper:
        self.n_features_in_ = X.shape[1]
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        cols = [c for c in self.columns if c in X.columns]
        return X.drop(columns=cols)


def build_preprocessing_pipeline(config: PreprocessingConfig | None = None) -> Pipeline:
    """Construct the versioned sklearn Pipeline for preprocessing."""
    cfg = config or PreprocessingConfig()
    steps: list[tuple[str, Any]] = [
        ("clean", DataCleaner()),
        (
            "features",
            FeatureEngineer(
                lag_windows=cfg.lag_windows,
                rolling_windows=cfg.rolling_windows,
            ),
        ),
        (
            "outliers",
            OutlierHandler(
                columns=["daily_cost", "cpu_utilization", "cpu_cost_ratio", "cost_pct_change_1"],
                multiplier=cfg.iqr_multiplier,
                clip=cfg.clip_outliers,
            ),
        ),
        (
            "impute",
            MissingValueHandler(
                numeric_strategy=cfg.numeric_impute_strategy,
                categorical_fill=cfg.categorical_impute_value,
                categorical_columns=list(cfg.categorical_features),
            ),
        ),
        (
            "encode",
            CategoricalEncoder(
                columns=list(cfg.categorical_features or DEFAULT_CATEGORICAL_FEATURES)
            ),
        ),
    ]
    if cfg.scale:
        steps.append(("scale", FeatureScaler()))
    steps.append(("drop_ids", ColumnDropper()))
    return Pipeline(steps=steps)


def split_features_target(
    frame: pd.DataFrame,
    *,
    target_column: str = TARGET_COLUMN,
) -> tuple[pd.DataFrame, pd.Series]:
    """Separate model matrix from target before/after preprocessing as needed."""
    if target_column not in frame.columns:
        raise ValueError(f"Target column '{target_column}' not found")
    y = frame[target_column].astype(float)
    X = frame.drop(columns=[target_column])
    return X, y


def transform_model_matrix(
    pipeline: Pipeline,
    frame: pd.DataFrame,
    *,
    target_column: str = TARGET_COLUMN,
) -> tuple[pd.DataFrame, pd.Series | None]:
    """
    Apply a fitted pipeline and return ``(X, y)``.

    ``daily_cost`` is retained through engineering (for lag stats) then removed
    from ``X`` so models do not see the label as a feature.
    """
    y = frame[target_column].astype(float) if target_column in frame.columns else None
    transformed = pipeline.transform(frame)
    if isinstance(transformed, pd.DataFrame) and target_column in transformed.columns:
        transformed = transformed.drop(columns=[target_column])
    return transformed, y
