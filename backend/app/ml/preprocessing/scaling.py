"""Numeric scaling transformers."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.preprocessing import StandardScaler


class FeatureScaler(BaseEstimator, TransformerMixin):
    """
    Standardize numeric features (zero mean / unit variance).

    Why StandardScaler:
    - XGBoost is scale-invariant, but recommendation / linear baselines and
      distance-based steps (and SHAP comparisons) benefit from comparable scales.
    - After IQR winsorizing, variance is stable enough for z-scoring.

    Boolean/calendar flags with small discrete ranges are still scaled for
    uniformity; tree models ignore the scaling harmlessly.
    """

    def __init__(self, columns: list[str] | None = None) -> None:
        self.columns = columns
        self.columns_: list[str] = []
        self.scaler_: StandardScaler | None = None
        self.passthrough_columns_: list[str] = []

    def fit(self, X: pd.DataFrame, y: Any = None) -> FeatureScaler:
        if self.columns is None:
            self.columns_ = X.select_dtypes(include=[np.number]).columns.tolist()
        else:
            self.columns_ = [c for c in self.columns if c in X.columns]

        self.passthrough_columns_ = [c for c in X.columns if c not in self.columns_]
        self.scaler_ = StandardScaler()
        if self.columns_:
            self.scaler_.fit(X[self.columns_].astype(float))
        self.n_features_in_ = X.shape[1]
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        if self.scaler_ is None:
            raise RuntimeError("FeatureScaler must be fitted before transform")

        frame = X.copy()
        passthrough = (
            frame[self.passthrough_columns_].copy()
            if self.passthrough_columns_
            else pd.DataFrame(index=frame.index)
        )
        if not self.columns_:
            return passthrough

        scaled = self.scaler_.transform(frame[self.columns_].astype(float))
        scaled_df = pd.DataFrame(scaled, columns=self.columns_, index=frame.index)
        return pd.concat([passthrough, scaled_df], axis=1)
