"""Tests for Isolation Forest anomaly detection."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from app.ml.anomaly.config import AnomalyConfig
from app.ml.anomaly.evaluator import (
    decision_to_anomaly_score,
    evaluate_anomaly_detection,
    explain_thresholds,
)
from app.ml.anomaly.predictor import AnomalyPredictor
from app.ml.anomaly.registry import AnomalyRegistry
from app.ml.anomaly.trainer import inject_eval_anomalies, train_anomaly_model
from app.ml.preprocessing.sample_data import make_cost_dataframe
from app.services.anomaly_service import AnomalyService


@pytest.fixture()
def panel() -> pd.DataFrame:
    return make_cost_dataframe(n_days=50, n_resources=2, seed=21)


@pytest.fixture()
def registry(tmp_path: Path) -> AnomalyRegistry:
    return AnomalyRegistry(root=tmp_path / "anomaly")


def test_evaluate_anomaly_metrics() -> None:
    y_true = np.array([0, 0, 1, 1, 0])
    y_pred = np.array([0, 1, 1, 1, 0])
    scores = np.array([0.1, 0.6, 0.9, 0.8, 0.2])
    metrics = evaluate_anomaly_detection(y_true, y_pred, scores=scores)
    assert metrics["precision"] > 0
    assert metrics["recall"] > 0
    assert metrics["f1"] > 0
    assert metrics["roc_auc"] > 0.5


def test_decision_to_anomaly_score_monotonic() -> None:
    decisions = np.array([0.2, 0.0, -0.2])
    scores = decision_to_anomaly_score(decisions)
    assert scores[2] > scores[1] > scores[0]


def test_inject_eval_anomalies(panel: pd.DataFrame) -> None:
    spiked, y_true = inject_eval_anomalies(
        panel.head(20),
        spike_fraction=0.2,
        spike_multiplier=10.0,
        random_state=0,
    )
    assert y_true.sum() >= 1
    assert spiked["daily_cost"].max() > panel.head(20)["daily_cost"].max()


def test_train_evaluate_save_predict(panel: pd.DataFrame, registry: AnomalyRegistry) -> None:
    cfg = AnomalyConfig(
        version="v1",
        min_train_rows=20,
        contamination=0.08,
        eval_spike_fraction=0.15,
        iforest_params={
            "n_estimators": 80,
            "contamination": 0.08,
            "n_jobs": 1,
            "random_state": 0,
        },
    )
    result = train_anomaly_model(panel, config=cfg)
    assert "precision" in result.metrics
    assert result.score_threshold > 0
    assert "daily_cost" in result.feature_names

    path = registry.save(result, version="v1", activate=True, notes="unit")
    assert (path / "model.joblib").exists()
    assert registry.get_active_version() == "v1"

    service = AnomalyService(registry=registry)
    out = service.predict(panel.tail(12))
    assert out["n_scored"] == 12
    assert out["model_version"] == "v1"
    assert "score_threshold" in out
    assert "thresholds" in out
    row = out["predictions"][0]
    assert "is_anomaly" in row
    assert "anomaly_score" in row


def test_registry_never_overwrites(panel: pd.DataFrame, registry: AnomalyRegistry) -> None:
    cfg = AnomalyConfig(
        version="v1",
        min_train_rows=20,
        contamination=0.05,
        iforest_params={"n_estimators": 40, "contamination": 0.05, "n_jobs": 1, "random_state": 1},
    )
    result = train_anomaly_model(panel, config=cfg)
    registry.save(result, version="v1", activate=True)
    with pytest.raises(FileExistsError):
        registry.save(result, version="v1", activate=False)


def test_anomaly_service_train_sample(registry: AnomalyRegistry) -> None:
    service = AnomalyService(registry=registry)
    out = service.train(
        None,
        activate=True,
        contamination=0.07,
        config=AnomalyConfig(
            version="v1",
            min_train_rows=20,
            iforest_params={"n_estimators": 50, "n_jobs": 1, "random_state": 2},
        ),
    )
    assert out["version"] == "v1"
    assert "evaluation" in out
    assert "thresholds" in out
    assert "contamination" in out["thresholds"]
    health = service.health()
    assert health["status"] == "ok"


def test_explain_thresholds() -> None:
    guide = explain_thresholds(
        {"contamination": 0.05}, {"score_threshold": 0.55, "decision_offset": -0.1}
    )
    assert "contamination" in guide
    assert "score_threshold" in guide
    assert "how_to_tune" in guide


def test_predictor_loads_active(panel: pd.DataFrame, registry: AnomalyRegistry) -> None:
    cfg = AnomalyConfig(
        version="v2",
        min_train_rows=20,
        iforest_params={"n_estimators": 40, "contamination": 0.05, "n_jobs": 1, "random_state": 3},
    )
    result = train_anomaly_model(panel, config=cfg)
    registry.save(result, version="v2", activate=True)
    predictor = AnomalyPredictor(registry=registry)
    frame = predictor.predict(panel.head(5))
    assert "is_anomaly" in frame.columns
    assert len(frame) == 5
