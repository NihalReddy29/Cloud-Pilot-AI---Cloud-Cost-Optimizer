"""Categorical encoding transformers."""

from __future__ import annotations

from typing import Any

import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.preprocessing import OneHotEncoder


class CategoricalEncoder(BaseEstimator, TransformerMixin):
    """
    One-hot encode low-cardinality FinOps categoricals.

    Why one-hot (not ordinal):
    - ``resource_type`` / ``region`` / ``instance_family`` have no natural order.
    - Tree models tolerate one-hots; linear/XGBoost both work with dense OHE
      at our expected cardinality (regions ~20, types ~7).

    ``handle_unknown='ignore'`` keeps inference resilient when a new region
    appears after training.
    """

    def __init__(self, columns: list[str] | None = None) -> None:
        self.columns = columns
        self.columns_: list[str] = []
        self.encoder_: OneHotEncoder | None = None
        self.passthrough_columns_: list[str] = []
        self.feature_names_: list[str] = []

    def fit(self, X: pd.DataFrame, y: Any = None) -> CategoricalEncoder:
        if self.columns is None:
            self.columns_ = X.select_dtypes(
                include=["object", "string", "category"]
            ).columns.tolist()
        else:
            self.columns_ = [c for c in self.columns if c in X.columns]

        self.passthrough_columns_ = [c for c in X.columns if c not in self.columns_]
        self.encoder_ = OneHotEncoder(
            handle_unknown="ignore",
            sparse_output=False,
            dtype=float,
        )
        if self.columns_:
            self.encoder_.fit(X[self.columns_].astype(str))
            self.feature_names_ = self.encoder_.get_feature_names_out(self.columns_).tolist()
        else:
            self.feature_names_ = []
        self.n_features_in_ = X.shape[1]
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        if self.encoder_ is None:
            raise RuntimeError("CategoricalEncoder must be fitted before transform")

        frame = X.copy()
        passthrough = (
            frame[self.passthrough_columns_].copy()
            if self.passthrough_columns_
            else pd.DataFrame(index=frame.index)
        )

        if not self.columns_:
            return passthrough

        encoded = self.encoder_.transform(frame[self.columns_].astype(str))
        encoded_df = pd.DataFrame(encoded, columns=self.feature_names_, index=frame.index)
        return pd.concat([passthrough, encoded_df], axis=1)

    def get_feature_names_out(self, input_features: Any = None) -> list[str]:
        return list(self.passthrough_columns_) + list(self.feature_names_)
