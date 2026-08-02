"""
Feature engineering for cloud cost forecasting / recommendation inputs.

Design rationale (FinOps domain):

1. Calendar features (dow/month/weekend)
   Cloud spend has weekly seasonality (weekday batch jobs, weekend scale-down)
   and monthly billing-cycle effects.

2. Lag features (1d, 7d)
   Autoregressive signal: yesterday and same-weekday-last-week are strong
   predictors of next-day cost without leaking future information.

3. Rolling mean / std (7d)
   Capture short-term level and volatility; high rolling std often precedes
   anomaly alerts and rightsizing recommendations.

4. Percent change (1d)
   Momentum / shock detector for sudden spend spikes.

5. cpu_cost_ratio
   Efficiency proxy: high cost with low CPU suggests idle/over-provisioned
   resources — useful for the recommendation model later.

All rolling/lag features are computed within entity partitions
(organization_id + resource_id) and shifted so training labels never see
the future.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin


class FeatureEngineer(BaseEstimator, TransformerMixin):
    """Create time, lag, rolling, and efficiency features."""

    def __init__(
        self,
        entity_columns: list[str] | None = None,
        lag_windows: tuple[int, ...] = (1, 7),
        rolling_windows: tuple[int, ...] = (7,),
        cost_column: str = "daily_cost",
        cpu_column: str = "cpu_utilization",
    ) -> None:
        self.entity_columns = entity_columns or ["organization_id", "resource_id"]
        self.lag_windows = lag_windows
        self.rolling_windows = rolling_windows
        self.cost_column = cost_column
        self.cpu_column = cpu_column
        self.feature_names_: list[str] = []

    def fit(self, X: pd.DataFrame, y: Any = None) -> FeatureEngineer:
        self.feature_names_ = [
            "day_of_week",
            "day_of_month",
            "month",
            "is_weekend",
            *[f"cost_lag_{w}" for w in self.lag_windows],
            *[f"cost_rolling_mean_{w}" for w in self.rolling_windows],
            *[f"cost_rolling_std_{w}" for w in self.rolling_windows],
            "cost_pct_change_1",
            "cpu_cost_ratio",
        ]
        self.n_features_in_ = X.shape[1]
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        frame = X.copy()
        if "recorded_at" not in frame.columns:
            raise ValueError("FeatureEngineer requires 'recorded_at'")
        if self.cost_column not in frame.columns:
            raise ValueError(f"FeatureEngineer requires '{self.cost_column}'")

        ts = pd.to_datetime(frame["recorded_at"], utc=True)
        frame["day_of_week"] = ts.dt.dayofweek.astype(float)
        frame["day_of_month"] = ts.dt.day.astype(float)
        frame["month"] = ts.dt.month.astype(float)
        frame["is_weekend"] = (ts.dt.dayofweek >= 5).astype(float)

        entity_cols = [c for c in self.entity_columns if c in frame.columns]
        if not entity_cols:
            entity_cols = ["_entity"]
            frame["_entity"] = "all"

        frame = frame.copy()
        parts = [
            self._transform_entity(group) for _, group in frame.groupby(entity_cols, sort=False)
        ]
        frame = pd.concat(parts, ignore_index=True)

        if "_entity" in frame.columns:
            frame = frame.drop(columns=["_entity"])
        return frame

    def _transform_entity(self, group: pd.DataFrame) -> pd.DataFrame:
        g = group.sort_values("recorded_at").copy()
        cost = pd.to_numeric(g[self.cost_column], errors="coerce")

        for window in self.lag_windows:
            g[f"cost_lag_{window}"] = cost.shift(window)

        for window in self.rolling_windows:
            shifted = cost.shift(1)
            g[f"cost_rolling_mean_{window}"] = shifted.rolling(window, min_periods=1).mean()
            g[f"cost_rolling_std_{window}"] = shifted.rolling(window, min_periods=1).std()

        g["cost_pct_change_1"] = cost.pct_change(1, fill_method=None).replace(
            [np.inf, -np.inf],
            np.nan,
        )

        if self.cpu_column in g.columns:
            cpu = pd.to_numeric(g[self.cpu_column], errors="coerce")
            g["cpu_cost_ratio"] = np.where(
                (cpu.notna()) & (cpu > 0) & (cost.notna()),
                cost / cpu,
                np.nan,
            )
        else:
            g["cpu_cost_ratio"] = np.nan
        return g

    def get_feature_names_out(self, input_features: Any = None) -> list[str]:
        return list(self.feature_names_)
