"""Evaluation metrics for cost forecasting."""

from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


def evaluate_regression(
    y_true: np.ndarray,
    y_pred: np.ndarray,
) -> dict[str, float]:
    """
    Compute standard regression metrics for FinOps cost forecasts.

    Metrics:
    - MAE: average absolute dollar error (budget-friendly interpretation)
    - RMSE: penalizes large misses harder than MAE (spike sensitivity)
    - MAPE: scale-free percentage error on |y| >= 1 (avoids free-tier blow-ups)
    - R2: share of variance explained vs predicting the mean
    - residual_mean / residual_std: calibrate residual-based prediction intervals
    """
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    residuals = y_true - y_pred

    mape: float
    mask = np.abs(y_true) >= 1.0
    if mask.any():
        mape = float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])))
    else:
        mape = float("nan")

    return {
        "mae": float(mean_absolute_error(y_true, y_pred)),
        "rmse": float(np.sqrt(mean_squared_error(y_true, y_pred))),
        "mape": mape,
        "r2": float(r2_score(y_true, y_pred)) if len(y_true) > 1 else 0.0,
        "residual_mean": float(np.mean(residuals)),
        "residual_std": float(np.std(residuals, ddof=1)) if len(residuals) > 1 else 0.0,
        "n_samples": float(len(y_true)),
    }


def prediction_interval(
    y_hat: np.ndarray,
    *,
    residual_std: float,
    residual_mean: float = 0.0,
    confidence: float = 0.95,
) -> tuple[np.ndarray, np.ndarray]:
    """
    Symmetric residual-based prediction interval.

    Assumes approximately normal residuals on the holdout set.
    z≈1.28 for 80%, z≈1.96 for 95%.
    """
    z_lookup = {0.80: 1.2815515655446004, 0.90: 1.6448536269514722, 0.95: 1.959963984540054}
    z = z_lookup.get(round(confidence, 2), 1.959963984540054)
    center = y_hat + residual_mean
    delta = z * max(residual_std, 0.0)
    lower = center - delta
    upper = center + delta
    return np.maximum(lower, 0.0), np.maximum(upper, 0.0)


def summarize_metrics(metrics: dict[str, Any]) -> str:
    """Human-readable one-liner for logs / API."""
    mape = metrics.get("mape")
    mape_str = f"{mape:.3%}" if mape == mape else "n/a"  # NaN check
    return (
        f"MAE={metrics.get('mae', 0):.3f} "
        f"RMSE={metrics.get('rmse', 0):.3f} "
        f"MAPE={mape_str} "
        f"R2={metrics.get('r2', 0):.3f}"
    )
