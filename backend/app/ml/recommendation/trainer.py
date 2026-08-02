"""
Train Random Forest recommendation models (action classifier + savings regressor).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.pipeline import Pipeline

from app.core.logging import get_logger
from app.ml.preprocessing.config import TARGET_COLUMN, PreprocessingConfig
from app.ml.preprocessing.pipeline import build_preprocessing_pipeline
from app.ml.recommendation.config import RecommendationConfig
from app.ml.recommendation.evaluator import (
    assign_recommendation_labels,
    evaluate_classification,
    evaluate_savings_regression,
    feature_importance_table,
    summarize_metrics,
)
from app.ml.recommendation.labels import LABEL_COLUMN, SAVINGS_COLUMN

logger = get_logger(__name__)

_PIPELINE_STEPS_AFTER_CLEAN = (
    "features",
    "outliers",
    "impute",
    "encode",
    "scale",
    "drop_ids",
)


@dataclass
class RecommendationTrainResult:
    """Artifacts from a recommendation training run."""

    classifier: RandomForestClassifier
    regressor: RandomForestRegressor
    preprocessor: Pipeline
    feature_names: list[str]
    class_names: list[str]
    metrics: dict[str, Any]
    config: RecommendationConfig
    feature_importance: list[dict[str, Any]]


def _temporal_train_test_split(
    frame: pd.DataFrame,
    *,
    test_size: float,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    ordered = frame.sort_values("recorded_at").reset_index(drop=True)
    n = len(ordered)
    if n < 5:
        raise ValueError("Need at least 5 rows to train a recommendation model")
    split = max(1, min(n - 1, int(n * (1 - test_size))))
    return ordered.iloc[:split].copy(), ordered.iloc[split:].copy()


def _transform_xy(
    preprocessor: Pipeline,
    frame: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.Series, pd.Series]:
    """
    Clean → weak labels on cleaned rows → remaining preprocessing.

    Labels are derived after cleaning so they stay aligned when the cleaner
    re-sorts / dedupes.
    """
    named = preprocessor.named_steps
    cleaned = named["clean"].transform(frame)
    labeled = assign_recommendation_labels(cleaned)
    y_cls = labeled[LABEL_COLUMN].astype(str)
    y_reg = labeled[SAVINGS_COLUMN].astype(float)

    data: pd.DataFrame = cleaned
    for step_name in _PIPELINE_STEPS_AFTER_CLEAN:
        step = named.get(step_name)
        if step is None:
            continue
        data = step.transform(data)

    if not isinstance(data, pd.DataFrame):
        raise TypeError("Preprocessor steps must return a pandas DataFrame")

    return data, y_cls.loc[data.index], y_reg.loc[data.index]


def train_recommendation_model(
    frame: pd.DataFrame,
    *,
    config: RecommendationConfig | None = None,
    preprocessing_config: PreprocessingConfig | None = None,
) -> RecommendationTrainResult:
    """
    Fit preprocessor + RF classifier (action) + RF regressor (monthly savings).
    """
    cfg = config or RecommendationConfig()
    pre_cfg = preprocessing_config or PreprocessingConfig(version=cfg.version)

    if TARGET_COLUMN not in frame.columns or "recorded_at" not in frame.columns:
        raise ValueError("Training frame must include 'recorded_at' and 'daily_cost'")

    # Drop any pre-attached labels so fit uses raw FinOps columns only.
    feature_frame = frame.drop(
        columns=[c for c in (LABEL_COLUMN, SAVINGS_COLUMN) if c in frame.columns]
    )
    train_df, test_df = _temporal_train_test_split(feature_frame, test_size=cfg.test_size)

    preprocessor = build_preprocessing_pipeline(pre_cfg)
    preprocessor.fit(train_df)

    X_train, y_train_cls, y_train_reg = _transform_xy(preprocessor, train_df)
    X_test, y_test_cls, y_test_reg = _transform_xy(preprocessor, test_df)

    if len(X_train) < cfg.min_train_rows:
        raise ValueError(
            f"Insufficient training rows after preprocessing: {len(X_train)} < {cfg.min_train_rows}"
        )
    if len(X_test) < 1:
        raise ValueError("Empty test split after preprocessing")

    feature_names = list(X_train.columns)
    X_test = X_test.reindex(columns=feature_names, fill_value=0.0)

    clf_params = dict(cfg.clf_params)
    clf_params["random_state"] = cfg.random_state
    reg_params = dict(cfg.reg_params)
    reg_params["random_state"] = cfg.random_state

    classifier = RandomForestClassifier(**clf_params)
    regressor = RandomForestRegressor(**reg_params)
    classifier.fit(X_train, y_train_cls)
    regressor.fit(X_train, y_train_reg)

    y_pred_cls = classifier.predict(X_test)
    y_pred_reg = np.maximum(regressor.predict(X_test), 0.0)

    metrics = evaluate_classification(y_test_cls.to_numpy(), y_pred_cls)
    metrics.update(evaluate_savings_regression(y_test_reg.to_numpy(), y_pred_reg))
    metrics["algorithm"] = "random_forest"
    metrics["n_train"] = float(len(X_train))
    metrics["n_test"] = float(len(X_test))
    metrics["classes"] = list(classifier.classes_)

    importance = feature_importance_table(
        feature_names,
        classifier.feature_importances_,
        top_n=cfg.top_n_features,
    )

    logger.info("Recommendation training complete: %s", summarize_metrics(metrics))

    return RecommendationTrainResult(
        classifier=classifier,
        regressor=regressor,
        preprocessor=preprocessor,
        feature_names=feature_names,
        class_names=[str(c) for c in classifier.classes_],
        metrics=metrics,
        config=cfg,
        feature_importance=importance,
    )
