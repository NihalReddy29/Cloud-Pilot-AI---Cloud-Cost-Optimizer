"""Tests for Random Forest recommendation models."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest
from app.ml.preprocessing.sample_data import make_cost_dataframe
from app.ml.recommendation.config import RecommendationConfig
from app.ml.recommendation.evaluator import (
    assign_recommendation_labels,
    explain_feature_importance,
    feature_importance_table,
)
from app.ml.recommendation.labels import LABEL_COLUMN, RECOMMENDATION_ACTIONS, SAVINGS_COLUMN
from app.ml.recommendation.predictor import RecommendationPredictor
from app.ml.recommendation.registry import RecommendationRegistry
from app.ml.recommendation.trainer import train_recommendation_model
from app.services.recommendation_service import RecommendationService


@pytest.fixture()
def panel() -> pd.DataFrame:
    return make_cost_dataframe(n_days=55, n_resources=4, seed=33)


@pytest.fixture()
def registry(tmp_path: Path) -> RecommendationRegistry:
    return RecommendationRegistry(root=tmp_path / "recommendation")


def test_assign_labels_cover_actions(panel: pd.DataFrame) -> None:
    labeled = assign_recommendation_labels(panel.dropna(subset=["daily_cost"]))
    assert LABEL_COLUMN in labeled.columns
    assert SAVINGS_COLUMN in labeled.columns
    assert labeled[SAVINGS_COLUMN].ge(0).all()
    # Expect multiple action types across a mixed panel
    assert labeled[LABEL_COLUMN].nunique() >= 2


def test_feature_importance_explanation() -> None:
    rows = feature_importance_table(
        ["daily_cost", "cpu_utilization", "storage_gb"],
        [0.5, 0.3, 0.2],
        top_n=3,
    )
    assert rows[0]["feature"] == "daily_cost"
    guide = explain_feature_importance(rows)
    assert "method" in guide
    assert "caveat" in guide


def test_train_evaluate_save_predict(panel: pd.DataFrame, registry: RecommendationRegistry) -> None:
    cfg = RecommendationConfig(
        version="v1",
        min_train_rows=30,
        confidence_floor=0.3,
        clf_params={
            "n_estimators": 60,
            "max_depth": 8,
            "min_samples_leaf": 1,
            "class_weight": "balanced",
            "n_jobs": 1,
            "random_state": 0,
        },
        reg_params={
            "n_estimators": 60,
            "max_depth": 8,
            "min_samples_leaf": 1,
            "n_jobs": 1,
            "random_state": 0,
        },
    )
    result = train_recommendation_model(panel, config=cfg)
    assert result.metrics["accuracy"] >= 0
    assert "savings_mae" in result.metrics
    assert result.feature_importance
    assert set(result.class_names).issubset(set(RECOMMENDATION_ACTIONS))

    path = registry.save(result, version="v1", activate=True)
    assert (path / "model.joblib").exists()
    assert (path / "feature_importance.json").exists()

    service = RecommendationService(registry=registry)
    out = service.predict(panel.tail(8))
    assert out["n_scored"] == 8
    row = out["predictions"][0]
    assert row["action"] in RECOMMENDATION_ACTIONS
    assert "probabilities" in row
    assert abs(sum(row["probabilities"].values()) - 1.0) < 1e-5
    assert row["estimated_monthly_savings"] >= 0
    assert "feature_importance_explanation" in out


def test_registry_never_overwrites(panel: pd.DataFrame, registry: RecommendationRegistry) -> None:
    cfg = RecommendationConfig(
        version="v1",
        min_train_rows=30,
        clf_params={"n_estimators": 40, "n_jobs": 1, "random_state": 1, "class_weight": "balanced"},
        reg_params={"n_estimators": 40, "n_jobs": 1, "random_state": 1},
    )
    result = train_recommendation_model(panel, config=cfg)
    registry.save(result, version="v1", activate=True)
    with pytest.raises(FileExistsError):
        registry.save(result, version="v1", activate=False)


def test_service_train_sample(registry: RecommendationRegistry) -> None:
    service = RecommendationService(registry=registry)
    out = service.train(
        None,
        activate=True,
        config=RecommendationConfig(
            version="v1",
            min_train_rows=30,
            clf_params={
                "n_estimators": 50,
                "n_jobs": 1,
                "random_state": 2,
                "class_weight": "balanced",
            },
            reg_params={"n_estimators": 50, "n_jobs": 1, "random_state": 2},
        ),
    )
    assert out["version"] == "v1"
    assert out["feature_importance"]
    assert "downsize" in " ".join(out["classes"]) or len(out["classes"]) >= 1
    guide = service.feature_importance_guide()
    assert guide["explanation"]["method"]
    assert service.health()["status"] == "ok"


def test_predictor_probabilities(panel: pd.DataFrame, registry: RecommendationRegistry) -> None:
    cfg = RecommendationConfig(
        version="v3",
        min_train_rows=30,
        clf_params={"n_estimators": 40, "n_jobs": 1, "random_state": 3, "class_weight": "balanced"},
        reg_params={"n_estimators": 40, "n_jobs": 1, "random_state": 3},
    )
    result = train_recommendation_model(panel, config=cfg)
    registry.save(result, version="v3", activate=True)
    predictor = RecommendationPredictor(registry=registry)
    frame = predictor.predict(panel.head(5))
    assert "confidence" in frame.columns
    assert any(c.startswith("proba_") for c in frame.columns)
    assert len(frame) == 5
