"""
Column contracts and defaults for FinOps preprocessing.

Raw frame expected by the pipeline (one row per org/resource/day):

======= ================= =================================================
Column  Type              Meaning
------- ----------------- -------------------------------------------------
recorded_at  datetime     Observation timestamp (UTC)
daily_cost   float        Account or resource daily spend (USD)
cpu_utilization float     Average CPU % (nullable for non-compute)
resource_type  category   ec2 | rds | s3 | lambda | ebs | elb | other | org
region       category     AWS region code (nullable)
instance_family category  e.g. m5, r6i (nullable)
======= ================= =================================================
"""

from __future__ import annotations

from dataclasses import dataclass, field

REQUIRED_COLUMNS: tuple[str, ...] = (
    "recorded_at",
    "daily_cost",
)

OPTIONAL_NUMERIC: tuple[str, ...] = (
    "cpu_utilization",
    "network_in_gb",
    "network_out_gb",
    "storage_gb",
)

OPTIONAL_CATEGORICAL: tuple[str, ...] = (
    "resource_type",
    "region",
    "instance_family",
)

TARGET_COLUMN = "daily_cost"

# Columns produced by feature engineering (before encoding/scaling)
ENGINEERED_NUMERIC: tuple[str, ...] = (
    "day_of_week",
    "day_of_month",
    "month",
    "is_weekend",
    "cost_lag_1",
    "cost_lag_7",
    "cost_rolling_mean_7",
    "cost_rolling_std_7",
    "cost_pct_change_1",
    "cpu_cost_ratio",
)

DEFAULT_NUMERIC_FEATURES: tuple[str, ...] = (
    "cpu_utilization",
    "network_in_gb",
    "network_out_gb",
    "storage_gb",
    *ENGINEERED_NUMERIC,
)

DEFAULT_CATEGORICAL_FEATURES: tuple[str, ...] = OPTIONAL_CATEGORICAL


@dataclass(frozen=True)
class PreprocessingConfig:
    """Tunable knobs for a preprocessing version."""

    version: str = "v1"
    iqr_multiplier: float = 1.5
    clip_outliers: bool = True
    numeric_impute_strategy: str = "median"
    categorical_impute_value: str = "unknown"
    scale: bool = True
    numeric_features: tuple[str, ...] = field(default_factory=lambda: DEFAULT_NUMERIC_FEATURES)
    categorical_features: tuple[str, ...] = field(
        default_factory=lambda: DEFAULT_CATEGORICAL_FEATURES
    )
    lag_windows: tuple[int, ...] = (1, 7)
    rolling_windows: tuple[int, ...] = (7,)
