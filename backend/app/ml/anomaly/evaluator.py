"""Evaluation metrics and threshold helpers for Isolation Forest."""

from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)


def evaluate_anomaly_detection(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    *,
    scores: np.ndarray | None = None,
) -> dict[str, float]:
    """
    Supervised metrics against ground-truth labels (1 = anomaly, 0 = normal).

    Used with synthetically injected spikes on a holdout panel because
    real FinOps streams rarely have dense labeled anomalies.
    """
    y_true = np.asarray(y_true, dtype=int)
    y_pred = np.asarray(y_pred, dtype=int)
    metrics: dict[str, float] = {
        "precision": float(precision_score(y_true, y_pred, zero_division=0.0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0.0)),
        "f1": float(f1_score(y_true, y_pred, zero_division=0.0)),
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "anomaly_rate_pred": float(np.mean(y_pred)),
        "anomaly_rate_true": float(np.mean(y_true)),
        "n_samples": float(len(y_true)),
        "n_anomalies_true": float(int(y_true.sum())),
        "n_anomalies_pred": float(int(y_pred.sum())),
    }
    if scores is not None and len(np.unique(y_true)) > 1:
        # Higher anomaly_score ⇒ more anomalous; ROC-AUC on that ranking.
        try:
            metrics["roc_auc"] = float(roc_auc_score(y_true, scores))
        except ValueError:
            metrics["roc_auc"] = float("nan")
    else:
        metrics["roc_auc"] = float("nan")
    return metrics


def decision_to_anomaly_score(decision: np.ndarray) -> np.ndarray:
    """
    Map IsolationForest ``decision_function`` to a [0, 1]-ish anomaly score.

    Lower decision ⇒ more anomalous. We invert and squash with a logistic so
    API consumers get an intuitive ``anomaly_score`` where 1 ≈ strongest outlier.
    """
    # decision typically in roughly [-0.5, 0.5]; negate so high = anomalous
    return 1.0 / (1.0 + np.exp(np.asarray(decision, dtype=float)))


def summarize_metrics(metrics: dict[str, Any]) -> str:
    auc = metrics.get("roc_auc")
    auc_str = f"{auc:.3f}" if isinstance(auc, float) and auc == auc else "n/a"
    return (
        f"P={metrics.get('precision', 0):.3f} "
        f"R={metrics.get('recall', 0):.3f} "
        f"F1={metrics.get('f1', 0):.3f} "
        f"AUC={auc_str} "
        f"rate={metrics.get('anomaly_rate_pred', 0):.3f}"
    )


def explain_thresholds(
    config_like: dict[str, Any], metrics: dict[str, Any] | None = None
) -> dict[str, str]:
    """Human-readable threshold documentation for API / docs."""
    contamination = config_like.get("contamination", 0.05)
    score_threshold = (metrics or {}).get("score_threshold")
    offset = (metrics or {}).get("decision_offset")
    return {
        "contamination": (
            f"contamination={contamination} — Isolation Forest hyperparameter: "
            "expected fraction of training points treated as outliers. "
            "Raising it flags more points; lowering it is stricter / quieter."
        ),
        "decision_offset": (
            f"decision_offset={offset if offset is not None else 'model.offset_'} — "
            "sklearn cutoff on decision_function. Scores below this are labeled anomaly (-1)."
        ),
        "score_threshold": (
            f"score_threshold={score_threshold if score_threshold is not None else 'derived'} — "
            "anomaly_score (= logistic(-decision)) at the decision offset. "
            "Predictions with anomaly_score ≥ this are flagged."
        ),
        "severity_bands": (
            "Severity uses margin below the decision offset: "
            "low (just past threshold) → medium → high → critical "
            "(deeply negative decision_function / high anomaly_score)."
        ),
        "how_to_tune": (
            "Too many false alarms → lower contamination (e.g. 0.01–0.03) and retrain. "
            "Missing real spikes → raise contamination (e.g. 0.08–0.15) or inspect "
            "feature coverage (lags, cpu_cost_ratio). Always re-check holdout F1/AUC."
        ),
    }
