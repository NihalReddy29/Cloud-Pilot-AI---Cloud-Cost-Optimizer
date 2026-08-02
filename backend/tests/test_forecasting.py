"""Tests for XGBoost cost forecasting — train, evaluate, version, predict."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from app.ml.forecasting.config import ForecastingConfig
from app.ml.forecasting.evaluator import evaluate_regression, prediction_interval
from app.ml.forecasting.predictor import ForecastPredictor
from app.ml.forecasting.registry import ForecastingRegistry
from app.ml.forecasting.trainer import prepare_next_day_target, train_forecast_model
from app.ml.preprocessing.sample_data import make_cost_dataframe
from app.services.forecast_service import ForecastService


@pytest.fixture()
def panel() -> pd.DataFrame:
    return make_cost_dataframe(n_days=50, n_resources=2, seed=11)


@pytest.fixture()
def registry(tmp_path: Path) -> ForecastingRegistry:
    return ForecastingRegistry(root=tmp_path / "forecasting")


def test_prepare_next_day_keeps_daily_cost(panel: pd.DataFrame) -> None:
    out = prepare_next_day_target(panel)
    assert "target_cost" in out.columns
    assert "daily_cost" in out.columns
    # Last day per resource dropped
    assert len(out) < len(panel)
    # target is next day's cost within entity
    entity = out[out["resource_id"] == "res-0"].reset_index(drop=True)
    raw = panel[panel["resource_id"] == "res-0"].sort_values("recorded_at").reset_index(drop=True)
    # Find a row where both current and next costs are finite
    for i in range(len(entity)):
        ts = entity.loc[i, "recorded_at"]
        # locate in raw
        idx = raw.index[raw["recorded_at"] == ts]
        if len(idx) == 0:
            continue
        j = int(idx[0])
        if j + 1 >= len(raw):
            continue
        nxt = raw.loc[j + 1, "daily_cost"]
        tgt = entity.loc[i, "target_cost"]
        if pd.notna(nxt) and pd.notna(tgt):
            assert float(tgt) == pytest.approx(float(nxt))
            break


def test_evaluate_regression_metrics() -> None:
    y_true = np.array([10.0, 20.0, 30.0, 40.0])
    y_pred = np.array([11.0, 18.0, 33.0, 39.0])
    metrics = evaluate_regression(y_true, y_pred)
    assert metrics["mae"] > 0
    assert metrics["rmse"] >= metrics["mae"]
    assert 0.0 <= metrics["mape"] < 1.0
    assert "residual_std" in metrics


def test_prediction_interval_non_negative() -> None:
    y_hat = np.array([5.0, 0.5])
    lower, upper = prediction_interval(y_hat, residual_std=2.0, confidence=0.95)
    assert (lower >= 0).all()
    assert (upper >= lower).all()


def test_train_evaluate_save_version_predict(
    panel: pd.DataFrame, registry: ForecastingRegistry
) -> None:
    cfg = ForecastingConfig(
        version="v1",
        min_train_rows=20,
        xgb_params={
            "n_estimators": 40,
            "max_depth": 3,
            "learning_rate": 0.1,
            "objective": "reg:squarederror",
            "n_jobs": 1,
            "random_state": 0,
        },
    )
    result = train_forecast_model(panel, config=cfg)
    assert result.metrics["mae"] >= 0
    assert result.metrics["n_test"] >= 1
    assert "daily_cost" in result.feature_names  # next-day model retains current cost

    path = registry.save(result, version="v1", activate=True, notes="unit test")
    assert (path / "model.joblib").exists()
    assert (path / "metrics.json").exists()
    assert registry.get_active_version() == "v1"

    service = ForecastService(registry=registry)
    preds = service.predict(panel.tail(10))
    assert preds["n_predictions"] == 10
    assert preds["model_version"] == "v1"
    row = preds["predictions"][0]
    assert "predicted_cost" in row
    assert "confidence_score" in row
    assert 0.0 < row["confidence_score"] <= 1.0
    assert "lower_95" in row and "upper_95" in row
    assert row["upper_95"] >= row["lower_95"]


def test_registry_never_overwrites(panel: pd.DataFrame, registry: ForecastingRegistry) -> None:
    cfg = ForecastingConfig(
        version="v1",
        min_train_rows=20,
        xgb_params={
            "n_estimators": 20,
            "max_depth": 2,
            "learning_rate": 0.2,
            "objective": "reg:squarederror",
            "n_jobs": 1,
            "random_state": 1,
        },
    )
    result = train_forecast_model(panel, config=cfg)
    registry.save(result, version="v1", activate=True)
    with pytest.raises(FileExistsError):
        registry.save(result, version="v1", activate=False)


def test_forecast_service_train_sample(registry: ForecastingRegistry) -> None:
    service = ForecastService(registry=registry)
    out = service.train(
        None,
        activate=True,
        config=ForecastingConfig(
            version="v1",
            min_train_rows=20,
            xgb_params={
                "n_estimators": 30,
                "max_depth": 3,
                "learning_rate": 0.1,
                "objective": "reg:squarederror",
                "n_jobs": 1,
                "random_state": 2,
            },
        ),
    )
    assert out["version"] == "v1"
    assert "evaluation" in out
    assert "mae" in out["evaluation"]
    health = service.health()
    assert health["status"] == "ok"
    assert health["active_version"] == "v1"


def test_predictor_loads_active(panel: pd.DataFrame, registry: ForecastingRegistry) -> None:
    cfg = ForecastingConfig(
        version="v2",
        min_train_rows=20,
        xgb_params={
            "n_estimators": 25,
            "max_depth": 3,
            "learning_rate": 0.15,
            "objective": "reg:squarederror",
            "n_jobs": 1,
            "random_state": 3,
        },
    )
    result = train_forecast_model(panel, config=cfg)
    registry.save(result, version="v2", activate=True)
    predictor = ForecastPredictor(registry=registry)
    frame = predictor.predict(panel.head(5))
    assert "predicted_cost" in frame.columns
    assert len(frame) == 5
