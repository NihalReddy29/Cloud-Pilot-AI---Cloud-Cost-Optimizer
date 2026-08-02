"""Missing-value handling transformers."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin


class MissingValueHandler(BaseEstimator, TransformerMixin):
    """
    Impute numeric and categorical gaps after cleaning / feature engineering.

    Strategies:
    - Numeric: median (robust to skewed cloud cost distributions).
    - Categorical: constant ``unknown`` (keeps a learnable bucket for rare/missing).
    - Engineered lag/rolling NaNs at series start are filled with column median
      fitted on the training fold only (no leakage from transform-time refit).
    """

    def __init__(
        self,
        numeric_columns: list[str] | None = None,
        categorical_columns: list[str] | None = None,
        numeric_strategy: str = "median",
        categorical_fill: str = "unknown",
    ) -> None:
        self.numeric_columns = numeric_columns
        self.categorical_columns = categorical_columns
        self.numeric_strategy = numeric_strategy
        self.categorical_fill = categorical_fill
        self.numeric_fill_values_: dict[str, float] = {}
        self.categorical_columns_: list[str] = []
        self.numeric_columns_: list[str] = []

    def fit(self, X: pd.DataFrame, y: Any = None) -> MissingValueHandler:
        frame = X
        if self.numeric_columns is None:
            self.numeric_columns_ = frame.select_dtypes(include=[np.number]).columns.tolist()
        else:
            self.numeric_columns_ = [c for c in self.numeric_columns if c in frame.columns]

        if self.categorical_columns is None:
            self.categorical_columns_ = frame.select_dtypes(
                include=["object", "string", "category"]
            ).columns.tolist()
        else:
            self.categorical_columns_ = [c for c in self.categorical_columns if c in frame.columns]

        for col in self.numeric_columns_:
            series = frame[col]
            if self.numeric_strategy == "mean":
                value = float(series.mean()) if series.notna().any() else 0.0
            else:
                value = float(series.median()) if series.notna().any() else 0.0
            if np.isnan(value):
                value = 0.0
            self.numeric_fill_values_[col] = value
        self.n_features_in_ = X.shape[1]
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        frame = X.copy()
        for col, value in self.numeric_fill_values_.items():
            if col in frame.columns:
                frame[col] = pd.to_numeric(frame[col], errors="coerce").fillna(value)

        for col in self.categorical_columns_:
            if col in frame.columns:
                frame[col] = frame[col].astype("string").fillna(self.categorical_fill).astype(str)
        return frame
