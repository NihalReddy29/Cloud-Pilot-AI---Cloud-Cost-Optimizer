"""Label synthesis and evaluation for recommendation models."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    precision_recall_fscore_support,
    r2_score,
)

from app.ml.preprocessing.config import TARGET_COLUMN
from app.ml.recommendation.labels import (
    LABEL_COLUMN,
    RECOMMENDATION_ACTIONS,
    SAVINGS_COLUMN,
)


def assign_recommendation_labels(frame: pd.DataFrame) -> pd.DataFrame:
    """
    Attach weak-supervision labels for training / demos.

    Rules encode FinOps heuristics (CPU vs cost vs storage vs type) so the
    Random Forest can learn a tabular policy when production labels are scarce.
    """
    out = frame.copy()
    actions: list[str] = []
    savings: list[float] = []

    for _, row in out.iterrows():
        action, monthly_savings = _label_row(row)
        actions.append(action)
        savings.append(monthly_savings)

    out[LABEL_COLUMN] = actions
    out[SAVINGS_COLUMN] = savings
    return out


def _label_row(row: pd.Series) -> tuple[str, float]:
    rtype = str(row.get("resource_type") or "").lower()
    cpu = row.get("cpu_utilization")
    cost = row.get(TARGET_COLUMN)
    storage = row.get("storage_gb")

    cost_f = float(cost) if pd.notna(cost) else 0.0
    storage_f = float(storage) if pd.notna(storage) else 0.0
    cpu_f = float(cpu) if pd.notna(cpu) else None
    monthly = max(cost_f, 0.0) * 30.0

    if rtype == "s3" or (storage_f >= 200 and (cpu_f is None or cpu_f < 15)):
        return "storage_optimization", round(0.22 * monthly, 4)

    if cpu_f is not None and cpu_f >= 75:
        return "upsize", round(0.08 * monthly, 4)

    if cpu_f is not None and cpu_f <= 25 and cost_f >= 15:
        return "downsize", round(0.32 * monthly, 4)

    if cpu_f is not None and 30 <= cpu_f <= 70 and cost_f >= 35:
        return "reserved_instance", round(0.35 * monthly, 4)

    if cost_f >= 25:
        return "downsize", round(0.18 * monthly, 4)

    return "reserved_instance", round(0.12 * monthly, 4)


def evaluate_classification(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    *,
    labels: tuple[str, ...] = RECOMMENDATION_ACTIONS,
) -> dict[str, Any]:
    precision, recall, f1, support = precision_recall_fscore_support(
        y_true,
        y_pred,
        labels=list(labels),
        zero_division=0.0,
        average=None,
    )
    per_class = {
        label: {
            "precision": float(precision[i]),
            "recall": float(recall[i]),
            "f1": float(f1[i]),
            "support": float(support[i]),
        }
        for i, label in enumerate(labels)
    }
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "macro_f1": float(f1_score(y_true, y_pred, average="macro", zero_division=0.0)),
        "weighted_f1": float(f1_score(y_true, y_pred, average="weighted", zero_division=0.0)),
        "per_class": per_class,
        "n_samples": float(len(y_true)),
    }


def evaluate_savings_regression(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    return {
        "savings_mae": float(mean_absolute_error(y_true, y_pred)),
        "savings_rmse": float(np.sqrt(mean_squared_error(y_true, y_pred))),
        "savings_r2": float(r2_score(y_true, y_pred)) if len(y_true) > 1 else 0.0,
    }


def feature_importance_table(
    feature_names: list[str],
    importances: np.ndarray,
    *,
    top_n: int = 15,
) -> list[dict[str, Any]]:
    """Sorted feature importance rows for API / XAI payloads."""
    pairs = sorted(
        zip(feature_names, np.asarray(importances, dtype=float), strict=True),
        key=lambda x: x[1],
        reverse=True,
    )
    total = float(sum(v for _, v in pairs)) or 1.0
    rows: list[dict[str, Any]] = []
    for name, value in pairs[:top_n]:
        rows.append(
            {
                "feature": name,
                "importance": float(value),
                "importance_pct": float(value / total),
                "explanation": explain_feature(name),
            }
        )
    return rows


def explain_feature(name: str) -> str:
    """Short FinOps interpretation of a feature name."""
    mapping = {
        "daily_cost": "Current daily spend level — primary driver of savings magnitude.",
        "cpu_utilization": "Utilization signal for downsize vs upsize rightsizing.",
        "cpu_cost_ratio": "Efficiency proxy: high cost with low CPU favors downsize.",
        "cost_lag_1": "Yesterday's spend — short-term momentum.",
        "cost_lag_7": "Same-weekday prior spend — weekly seasonality.",
        "cost_rolling_mean_7": "Recent average spend level.",
        "cost_rolling_std_7": "Spend volatility — unstable workloads resist RI commits.",
        "cost_pct_change_1": "Day-over-day shock detector.",
        "storage_gb": "Storage footprint — drives storage_optimization actions.",
        "network_in_gb": "Ingress volume — context for data-heavy workloads.",
        "network_out_gb": "Egress volume — often tied to transfer cost waste.",
        "day_of_week": "Weekly calendar effects on batch vs interactive spend.",
        "is_weekend": "Weekend scale-down patterns.",
        "month": "Billing-cycle / month-end effects.",
    }
    if name in mapping:
        return mapping[name]
    if name.startswith("resource_type_"):
        return f"One-hot resource type ({name.replace('resource_type_', '')}) — action priors differ by service."
    if name.startswith("region_"):
        return (
            f"One-hot region ({name.replace('region_', '')}) — pricing / RI availability context."
        )
    if name.startswith("instance_family_"):
        return f"One-hot instance family ({name.replace('instance_family_', '')}) — rightsizing candidate set."
    return "Engineered / encoded FinOps feature contributing to the Random Forest split gain."


def explain_feature_importance(rows: list[dict[str, Any]]) -> dict[str, str]:
    """Narrative explanation of how to read feature importance."""
    top = rows[0]["feature"] if rows else "n/a"
    return {
        "method": (
            "Random Forest classifier ``feature_importances_`` (mean decrease in impurity / Gini). "
            "Higher ⇒ the feature was used more often in informative splits."
        ),
        "caveat": (
            "Impurity importance can favor high-cardinality or correlated features; "
            "treat rankings as directional, not causal. Prefer domain checks "
            "(CPU vs cost vs storage) when acting on a recommendation."
        ),
        "top_feature": f"Highest-ranked feature in this model: {top}.",
        "how_to_use": (
            "Compare top features to the predicted action: e.g. low cpu_utilization + high "
            "daily_cost supporting downsize; storage_gb / resource_type_s3 supporting "
            "storage_optimization; stable mid cpu + cost supporting reserved_instance."
        ),
    }


def summarize_metrics(metrics: dict[str, Any]) -> str:
    return (
        f"acc={metrics.get('accuracy', 0):.3f} "
        f"macro_f1={metrics.get('macro_f1', 0):.3f} "
        f"savings_mae={metrics.get('savings_mae', 0):.2f}"
    )


def classification_report_dict(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    *,
    labels: tuple[str, ...] = RECOMMENDATION_ACTIONS,
) -> dict[str, Any]:
    return classification_report(
        y_true,
        y_pred,
        labels=list(labels),
        output_dict=True,
        zero_division=0.0,
    )
