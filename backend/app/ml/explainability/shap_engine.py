"""
SHAP TreeExplainer helpers for CloudPilot forecasting and recommendations.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from app.ml.explainability.config import ExplainabilityConfig
from app.ml.recommendation.evaluator import explain_feature

try:
    import shap
except ImportError as exc:  # pragma: no cover - surfaced as clear runtime error
    shap = None  # type: ignore[assignment]
    _SHAP_IMPORT_ERROR = exc
else:
    _SHAP_IMPORT_ERROR = None


def require_shap() -> None:
    if shap is None:
        raise ImportError(
            "shap is required for Explainable AI. Install with: pip install shap"
        ) from _SHAP_IMPORT_ERROR


def _as_float_matrix(X: pd.DataFrame) -> np.ndarray:
    return np.asarray(X, dtype=float)


def sample_background(
    X: pd.DataFrame,
    *,
    max_rows: int,
    random_state: int,
) -> pd.DataFrame:
    if len(X) <= max_rows:
        return X
    return X.sample(n=max_rows, random_state=random_state)


def mean_abs_importance(
    shap_matrix: np.ndarray,
    feature_names: list[str],
    *,
    top_n: int,
) -> list[dict[str, Any]]:
    """Global feature importance = mean(|SHAP|) across explained rows."""
    abs_mean = np.mean(np.abs(shap_matrix), axis=0)
    total = float(np.sum(abs_mean)) or 1.0
    pairs = sorted(
        zip(feature_names, abs_mean.tolist(), strict=True),
        key=lambda x: x[1],
        reverse=True,
    )
    rows: list[dict[str, Any]] = []
    for name, value in pairs[:top_n]:
        rows.append(
            {
                "feature": name,
                "importance": float(value),
                "importance_pct": float(value / total),
                "source": "shap_mean_abs",
                "explanation": explain_feature(name),
            }
        )
    return rows


def instance_top_features(
    shap_row: np.ndarray,
    feature_names: list[str],
    *,
    top_n: int,
) -> list[dict[str, Any]]:
    order = np.argsort(np.abs(shap_row))[::-1][:top_n]
    out: list[dict[str, Any]] = []
    for idx in order:
        value = float(shap_row[idx])
        out.append(
            {
                "feature": feature_names[idx],
                "shap_value": value,
                "abs_shap": abs(value),
                "direction": "increases" if value >= 0 else "decreases",
                "explanation": explain_feature(feature_names[idx]),
            }
        )
    return out


def shap_values_to_matrix(
    shap_values: Any,
    *,
    n_features: int,
    predicted_class_indices: np.ndarray | None = None,
) -> tuple[np.ndarray, float | list[float]]:
    """
    Normalize TreeExplainer output to ``(n_rows, n_features)``.

    Multiclass RF returns a list/3D array — we select the predicted class
    for local explanations and average |SHAP| across classes for globals
    is handled by the caller via the returned matrix of selected classes.
    """
    if isinstance(shap_values, list):
        # list of (n, f) per class
        stacked = np.stack([np.asarray(s, dtype=float) for s in shap_values], axis=0)
        # stacked: (C, N, F)
        if predicted_class_indices is None:
            # average signed values across classes (less ideal); use mean abs later
            matrix = np.mean(stacked, axis=0)
        else:
            matrix = np.zeros((stacked.shape[1], stacked.shape[2]), dtype=float)
            for i, cls_idx in enumerate(predicted_class_indices):
                matrix[i] = stacked[int(cls_idx), i]
        return matrix, 0.0

    arr = np.asarray(shap_values, dtype=float)
    if arr.ndim == 3:
        # (N, F, C) or (N, C, F) depending on shap version — detect by n_features
        if arr.shape[1] == n_features:
            # (N, F, C)
            if predicted_class_indices is None:
                matrix = arr.mean(axis=2)
            else:
                matrix = np.zeros((arr.shape[0], n_features), dtype=float)
                for i, cls_idx in enumerate(predicted_class_indices):
                    matrix[i] = arr[i, :, int(cls_idx)]
            return matrix, 0.0
        # (N, C, F)
        if predicted_class_indices is None:
            matrix = arr.mean(axis=1)
        else:
            matrix = np.zeros((arr.shape[0], n_features), dtype=float)
            for i, cls_idx in enumerate(predicted_class_indices):
                matrix[i] = arr[i, int(cls_idx), :]
        return matrix, 0.0

    if arr.ndim != 2:
        raise ValueError(f"Unexpected SHAP values shape: {arr.shape}")
    return arr, 0.0


def explain_tree_model(
    model: Any,
    X: pd.DataFrame,
    *,
    config: ExplainabilityConfig | None = None,
    task: str = "regression",
    predicted_labels: np.ndarray | None = None,
    class_names: list[str] | None = None,
) -> dict[str, Any]:
    """
    Compute SHAP values for a tree model (XGBoost / RandomForest).

    Returns a JSON-serializable explanation payload (without plot paths).
    """
    require_shap()
    cfg = config or ExplainabilityConfig()
    if X.empty:
        raise ValueError("Cannot explain an empty feature matrix")

    feature_names = list(X.columns)
    background = sample_background(
        X, max_rows=cfg.max_background_rows, random_state=cfg.random_state
    )
    explain_frame = X.head(cfg.max_explain_rows)
    X_bg = _as_float_matrix(background)
    X_ex = _as_float_matrix(explain_frame)

    explainer = shap.TreeExplainer(model, data=X_bg)
    # RF probability outputs can fail the strict additivity check by a small margin.
    raw_values = explainer.shap_values(X_ex, check_additivity=False)
    expected = explainer.expected_value

    predicted_class_indices = None
    if task == "classification" and predicted_labels is not None and class_names:
        name_to_idx = {str(c): i for i, c in enumerate(class_names)}
        predicted_class_indices = np.array(
            [name_to_idx.get(str(lbl), 0) for lbl in predicted_labels[: len(explain_frame)]],
            dtype=int,
        )

    matrix, _ = shap_values_to_matrix(
        raw_values,
        n_features=len(feature_names),
        predicted_class_indices=predicted_class_indices,
    )
    # Truncate if shap returned more rows
    matrix = matrix[: len(explain_frame)]

    if isinstance(expected, (list, np.ndarray)):
        expected_arr = np.asarray(expected, dtype=float).ravel()
        if predicted_class_indices is not None and len(expected_arr) > 1:
            base_values = [float(expected_arr[i]) for i in predicted_class_indices]
            base_value: float | list[float] = base_values
        else:
            base_value = float(np.mean(expected_arr))
    else:
        base_value = float(expected)

    global_importance = mean_abs_importance(matrix, feature_names, top_n=cfg.top_n_features)

    instances: list[dict[str, Any]] = []
    for i in range(len(explain_frame)):
        shap_row = matrix[i]
        feature_values = {name: float(explain_frame.iloc[i][name]) for name in feature_names}
        local_base = base_value[i] if isinstance(base_value, list) else base_value
        instances.append(
            {
                "index": i,
                "base_value": local_base,
                "shap_sum": float(np.sum(shap_row)),
                "top_features": instance_top_features(
                    shap_row, feature_names, top_n=cfg.top_n_features
                ),
                "shap_values": {name: float(shap_row[j]) for j, name in enumerate(feature_names)},
                "feature_values": feature_values,
            }
        )

    return {
        "task": task,
        "n_explained": len(instances),
        "n_features": len(feature_names),
        "feature_names": feature_names,
        "base_value": base_value
        if not isinstance(base_value, list)
        else float(np.mean(base_value)),
        "global_feature_importance": global_importance,
        "instances": instances,
        "shap_matrix": matrix,  # kept for plotting; stripped before JSON persist
    }
