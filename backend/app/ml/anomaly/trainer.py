"""
Train an Isolation Forest on a preprocessed FinOps cost panel.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.pipeline import Pipeline

from app.core.logging import get_logger
from app.ml.anomaly.config import AnomalyConfig
from app.ml.anomaly.evaluator import (
    decision_to_anomaly_score,
    evaluate_anomaly_detection,
    summarize_metrics,
)
from app.ml.preprocessing.config import TARGET_COLUMN, PreprocessingConfig
from app.ml.preprocessing.pipeline import build_preprocessing_pipeline, transform_model_matrix

logger = get_logger(__name__)


@dataclass
class AnomalyTrainResult:
    """Artifacts produced by an anomaly training run."""

    model: IsolationForest
    preprocessor: Pipeline
    feature_names: list[str]
    metrics: dict[str, Any]
    config: AnomalyConfig
    score_threshold: float
    decision_offset: float


def _temporal_train_test_split(
    frame: pd.DataFrame,
    *,
    test_size: float,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    ordered = frame.sort_values("recorded_at").reset_index(drop=True)
    n = len(ordered)
    if n < 5:
        raise ValueError("Need at least 5 rows to train an anomaly model")
    split = max(1, min(n - 1, int(n * (1 - test_size))))
    return ordered.iloc[:split].copy(), ordered.iloc[split:].copy()


def _features_matrix(preprocessor: Pipeline, frame: pd.DataFrame) -> pd.DataFrame:
    """Keep daily_cost as a feature — anomalies often live in the cost level itself."""
    X, _ = transform_model_matrix(preprocessor, frame, target_column="__anomaly_keep_daily_cost__")
    return X


def inject_eval_anomalies(
    frame: pd.DataFrame,
    *,
    spike_fraction: float,
    spike_multiplier: float,
    random_state: int,
) -> tuple[pd.DataFrame, np.ndarray]:
    """
    Inject cost spikes into a copy of the panel for holdout evaluation labels.

    Returns ``(spiked_frame, y_true)`` where y_true is 1 for injected rows.
    """
    out = frame.copy().reset_index(drop=True)
    n = len(out)
    rng = np.random.default_rng(random_state)
    k = max(1, int(round(n * spike_fraction)))
    idx = rng.choice(n, size=min(k, n), replace=False)
    y_true = np.zeros(n, dtype=int)
    y_true[idx] = 1
    costs = pd.to_numeric(out[TARGET_COLUMN], errors="coerce")
    baseline = costs.median(skipna=True)
    if pd.isna(baseline) or baseline <= 0:
        baseline = 50.0
    for i in idx:
        current = costs.iloc[i]
        base = float(current) if pd.notna(current) and float(current) > 0 else float(baseline)
        out.loc[i, TARGET_COLUMN] = base * spike_multiplier
    return out, y_true


def train_anomaly_model(
    frame: pd.DataFrame,
    *,
    config: AnomalyConfig | None = None,
    preprocessing_config: PreprocessingConfig | None = None,
) -> AnomalyTrainResult:
    """
    Fit preprocessor + Isolation Forest; evaluate on a spiked temporal holdout.
    """
    cfg = config or AnomalyConfig()
    # Keep contamination in sync between config field and iforest params.
    params = dict(cfg.iforest_params)
    params["contamination"] = cfg.contamination
    params["random_state"] = cfg.random_state
    cfg = replace(cfg, iforest_params=params)

    pre_cfg = preprocessing_config or PreprocessingConfig(version=cfg.version)

    if TARGET_COLUMN not in frame.columns or "recorded_at" not in frame.columns:
        raise ValueError("Training frame must include 'recorded_at' and 'daily_cost'")

    train_df, test_df = _temporal_train_test_split(frame, test_size=cfg.test_size)

    preprocessor = build_preprocessing_pipeline(pre_cfg)
    preprocessor.fit(train_df)

    X_train = _features_matrix(preprocessor, train_df)
    if len(X_train) < cfg.min_train_rows:
        raise ValueError(
            f"Insufficient training rows after preprocessing: {len(X_train)} < {cfg.min_train_rows}"
        )

    model = IsolationForest(**params)
    model.fit(X_train)

    decision_offset = float(model.offset_)
    # anomaly_score threshold corresponding to the decision offset
    score_threshold = float(decision_to_anomaly_score(np.array([decision_offset]))[0])

    # Holdout: inject synthetic spikes, then score
    spiked, y_true = inject_eval_anomalies(
        test_df,
        spike_fraction=cfg.eval_spike_fraction,
        spike_multiplier=cfg.eval_spike_multiplier,
        random_state=cfg.random_state + 7,
    )
    X_test = _features_matrix(preprocessor, spiked)
    X_test = X_test.reindex(columns=list(X_train.columns), fill_value=0.0)

    # Align labels if preprocessing dropped rows (should be rare on clean panels)
    if len(X_test) != len(y_true):
        y_true = y_true[: len(X_test)]

    raw_pred = model.predict(X_test)  # -1 anomaly, 1 normal
    y_pred = (raw_pred == -1).astype(int)
    decisions = model.decision_function(X_test)
    scores = decision_to_anomaly_score(decisions)

    metrics = evaluate_anomaly_detection(y_true, y_pred, scores=scores)
    metrics["algorithm"] = "isolation_forest"
    metrics["contamination"] = float(cfg.contamination)
    metrics["decision_offset"] = decision_offset
    metrics["score_threshold"] = score_threshold
    metrics["n_train"] = float(len(X_train))
    metrics["train_anomaly_rate"] = float(np.mean(model.predict(X_train) == -1))

    logger.info("Anomaly training complete: %s", summarize_metrics(metrics))

    return AnomalyTrainResult(
        model=model,
        preprocessor=preprocessor,
        feature_names=list(X_train.columns),
        metrics=metrics,
        config=cfg,
        score_threshold=score_threshold,
        decision_offset=decision_offset,
    )
