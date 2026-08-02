"""Data cleaning transformers for FinOps frames."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin

from app.ml.preprocessing.config import OPTIONAL_CATEGORICAL, OPTIONAL_NUMERIC, REQUIRED_COLUMNS


class DataCleaner(BaseEstimator, TransformerMixin):
    """
    Normalize dtypes, drop exact duplicates, and ensure required columns.

    Cleaning decisions:
    - Parse ``recorded_at`` to UTC-aware timestamps for consistent lags.
    - Coerce numerics with ``errors='coerce'`` so bad strings become NaN
      (handled later by imputation) instead of crashing the pipeline.
    - Sort by entity keys + time so lag/rolling features are causal.
    - Drop duplicate (entity, timestamp) rows keeping the last observation.
    """

    def __init__(
        self,
        entity_columns: list[str] | None = None,
        required_columns: tuple[str, ...] = REQUIRED_COLUMNS,
    ) -> None:
        self.entity_columns = entity_columns or ["organization_id", "resource_id"]
        self.required_columns = required_columns

    def fit(self, X: pd.DataFrame, y: Any = None) -> DataCleaner:
        missing = [col for col in self.required_columns if col not in X.columns]
        if missing:
            raise ValueError(f"Missing required columns for cleaning: {missing}")
        self.n_features_in_ = X.shape[1]
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        frame = X.copy()
        for col in self.required_columns:
            if col not in frame.columns:
                raise ValueError(f"Missing required column '{col}'")

        frame["recorded_at"] = pd.to_datetime(frame["recorded_at"], utc=True, errors="coerce")
        if frame["recorded_at"].isna().any():
            raise ValueError("recorded_at contains values that could not be parsed")

        for col in OPTIONAL_NUMERIC:
            if col in frame.columns:
                frame[col] = pd.to_numeric(frame[col], errors="coerce")

        if "daily_cost" in frame.columns:
            frame["daily_cost"] = pd.to_numeric(frame["daily_cost"], errors="coerce")

        for col in OPTIONAL_CATEGORICAL:
            if col in frame.columns:
                frame[col] = (
                    frame[col]
                    .astype("string")
                    .str.strip()
                    .str.lower()
                    .replace({"": np.nan, "nan": np.nan, "none": np.nan})
                )

        # Ensure optional entity columns exist for grouping.
        for col in self.entity_columns:
            if col not in frame.columns:
                frame[col] = "unknown"

        sort_cols = [c for c in self.entity_columns if c in frame.columns] + ["recorded_at"]
        frame = frame.sort_values(sort_cols).reset_index(drop=True)

        dedupe_cols = [c for c in self.entity_columns if c in frame.columns] + ["recorded_at"]
        frame = frame.drop_duplicates(subset=dedupe_cols, keep="last").reset_index(drop=True)

        # Negative costs are almost always billing corrections / bad rows for ML.
        if "daily_cost" in frame.columns:
            frame.loc[frame["daily_cost"] < 0, "daily_cost"] = np.nan

        return frame
