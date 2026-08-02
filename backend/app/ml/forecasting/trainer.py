"""
Train an XGBoost cost forecasting model on a preprocessed FinOps panel.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd
from sklearn.pipeline import Pipeline
from xgboost import XGBRegressor

from app.core.logging import get_logger
from app.ml.forecasting.config import ForecastingConfig
from app.ml.forecasting.evaluator import evaluate_regression, summarize_metrics
from app.ml.preprocessing.config import TARGET_COLUMN, PreprocessingConfig
from app.ml.preprocessing.pipeline import build_preprocessing_pipeline

logger = get_logger(__name__)

FORECAST_TARGET_COLUMN = "target_cost"

_PIPELINE_STEPS_AFTER_CLEAN = (
    "features",
    "outliers",
    "impute",
    "encode",
    "scale",
    "drop_ids",
)


@dataclass
class ForecastTrainResult:
    """Artifacts produced by a training run."""

    model: XGBRegressor
    preprocessor: Pipeline
    feature_names: list[str]
    metrics: dict[str, Any]
    config: ForecastingConfig
    residual_mean: float
    residual_std: float


def _temporal_train_test_split(
    frame: pd.DataFrame,
    *,
    test_size: float,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split by time (last fraction held out) — never shuffle time series."""
    ordered = frame.sort_values("recorded_at").reset_index(drop=True)
    n = len(ordered)
    if n < 5:
        raise ValueError("Need at least 5 rows to train a forecast model")
    split = max(1, min(n - 1, int(n * (1 - test_size))))
    return ordered.iloc[:split].copy(), ordered.iloc[split:].copy()


def prepare_next_day_target(frame: pd.DataFrame) -> pd.DataFrame:
    """
    Attach next-day ``target_cost`` within each entity (for tests / inspection).

    Training uses :func:`_transform_forecast_xy` so the shift is computed
    **inside each fold** after cleaning (avoids train/test boundary leakage).
    """
    out = frame.copy()
    sort_cols = [c for c in ("organization_id", "resource_id", "recorded_at") if c in out.columns]
    if sort_cols:
        out = out.sort_values(sort_cols).reset_index(drop=True)
    out[FORECAST_TARGET_COLUMN] = _next_day_series(out)
    return out.dropna(subset=[FORECAST_TARGET_COLUMN]).reset_index(drop=True)


def _next_day_series(frame: pd.DataFrame) -> pd.Series:
    """Next-day daily_cost within entity partitions (NaN on each entity's last row)."""
    entity_cols = [c for c in ("organization_id", "resource_id") if c in frame.columns]
    if not entity_cols:
        return frame[TARGET_COLUMN].shift(-1)
    return frame.groupby(entity_cols, sort=False)[TARGET_COLUMN].shift(-1)


def _transform_forecast_xy(
    preprocessor: Pipeline,
    frame: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.Series]:
    """
    Clean → next-day target within fold → remaining preprocessing.

    ``daily_cost`` stays in ``X`` (day-t feature). ``y`` is day t+1 cost.
    Computing the shift after the train/test split prevents leaking holdout
    labels into the training targets at the boundary.
    """
    named = preprocessor.named_steps
    cleaned = named["clean"].transform(frame)
    y = _next_day_series(cleaned)

    data: pd.DataFrame = cleaned
    for step_name in _PIPELINE_STEPS_AFTER_CLEAN:
        step = named.get(step_name)
        if step is None:
            continue
        data = step.transform(data)

    if not isinstance(data, pd.DataFrame):
        raise TypeError("Preprocessor steps must return a pandas DataFrame")

    mask = y.notna()
    X = data.loc[mask].copy()
    y_out = y.loc[mask].astype(float)
    # Keep current daily_cost as a feature for next-day forecasting.
    return X, y_out


def train_forecast_model(
    frame: pd.DataFrame,
    *,
    config: ForecastingConfig | None = None,
    preprocessing_config: PreprocessingConfig | None = None,
) -> ForecastTrainResult:
    """
    Fit preprocessor + XGBoost regressor and evaluate on a temporal holdout.
    """
    cfg = config or ForecastingConfig()
    pre_cfg = preprocessing_config or PreprocessingConfig(version=cfg.version)

    if TARGET_COLUMN not in frame.columns or "recorded_at" not in frame.columns:
        raise ValueError("Training frame must include 'recorded_at' and 'daily_cost'")

    train_df, test_df = _temporal_train_test_split(frame, test_size=cfg.test_size)

    preprocessor = build_preprocessing_pipeline(pre_cfg)
    preprocessor.fit(train_df)

    X_train, y_train = _transform_forecast_xy(preprocessor, train_df)
    X_test, y_test = _transform_forecast_xy(preprocessor, test_df)

    if len(X_train) < cfg.min_train_rows:
        raise ValueError(
            f"Insufficient training rows after preprocessing: {len(X_train)} < {cfg.min_train_rows}"
        )
    if len(X_test) < 1:
        raise ValueError("Empty test split after preprocessing")

    feature_names = list(X_train.columns)
    X_test = X_test.reindex(columns=feature_names, fill_value=0.0)

    params = dict(cfg.xgb_params)
    params["random_state"] = cfg.random_state
    model = XGBRegressor(**params)
    model.fit(X_train, y_train)

    y_pred_test = model.predict(X_test)
    metrics = evaluate_regression(y_test.to_numpy(), y_pred_test)
    metrics["n_train"] = float(len(X_train))
    metrics["n_test"] = float(len(X_test))
    metrics["algorithm"] = "xgboost_regressor"

    y_pred_train = model.predict(X_train)
    train_metrics = evaluate_regression(y_train.to_numpy(), y_pred_train)
    metrics["train_mae"] = train_metrics["mae"]
    metrics["train_rmse"] = train_metrics["rmse"]
    metrics["train_r2"] = train_metrics["r2"]

    logger.info("Forecast training complete: %s", summarize_metrics(metrics))

    return ForecastTrainResult(
        model=model,
        preprocessor=preprocessor,
        feature_names=feature_names,
        metrics=metrics,
        config=cfg,
        residual_mean=float(metrics["residual_mean"]),
        residual_std=float(metrics["residual_std"]),
    )
