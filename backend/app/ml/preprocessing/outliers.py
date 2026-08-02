"""Outlier handling transformers."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin


class OutlierHandler(BaseEstimator, TransformerMixin):
    """
    Detect and treat univariate outliers with the IQR rule.

    Why IQR (not z-score):
    - Cloud spend is right-skewed; mean/std are unstable.
    - IQR uses quartiles and is robust to extreme spikes (runaway resources,
      one-off credits).

    Treatment: winsorize (clip) to [Q1 - k*IQR, Q3 + k*IQR] so we keep the
    row (important for time-series continuity) but limit leverage on models.
    """

    def __init__(
        self,
        columns: list[str] | None = None,
        multiplier: float = 1.5,
        clip: bool = True,
    ) -> None:
        self.columns = columns
        self.multiplier = multiplier
        self.clip = clip
        self.bounds_: dict[str, tuple[float, float]] = {}
        self.columns_: list[str] = []

    def fit(self, X: pd.DataFrame, y: Any = None) -> OutlierHandler:
        if self.columns is None:
            self.columns_ = [
                c
                for c in X.select_dtypes(include=[np.number]).columns
                if c not in {"day_of_week", "day_of_month", "month", "is_weekend"}
            ]
        else:
            self.columns_ = [c for c in self.columns if c in X.columns]

        for col in self.columns_:
            series = pd.to_numeric(X[col], errors="coerce").dropna()
            if series.empty:
                continue
            q1 = float(series.quantile(0.25))
            q3 = float(series.quantile(0.75))
            iqr = q3 - q1
            lower = q1 - self.multiplier * iqr
            upper = q3 + self.multiplier * iqr
            self.bounds_[col] = (lower, upper)
        self.n_features_in_ = X.shape[1]
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        frame = X.copy()
        if not self.clip:
            return frame
        for col, (lower, upper) in self.bounds_.items():
            if col in frame.columns:
                frame[col] = pd.to_numeric(frame[col], errors="coerce").clip(lower, upper)
        return frame

    def outlier_mask(self, X: pd.DataFrame) -> pd.DataFrame:
        """Return boolean mask of outliers per fitted column (diagnostics)."""
        masks: dict[str, pd.Series] = {}
        for col, (lower, upper) in self.bounds_.items():
            if col not in X.columns:
                continue
            series = pd.to_numeric(X[col], errors="coerce")
            masks[col] = (series < lower) | (series > upper)
        return pd.DataFrame(masks, index=X.index)
