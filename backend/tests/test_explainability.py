"""Tests for SHAP explainability (forecasts + recommendations)."""

from __future__ import annotations

from pathlib import Path

import pytest
from app.ml.explainability.config import ExplainabilityConfig
from app.ml.explainability.store import ExplanationStore
from app.ml.forecasting.config import ForecastingConfig
from app.ml.forecasting.registry import ForecastingRegistry
from app.ml.forecasting.trainer import train_forecast_model
from app.ml.preprocessing.sample_data import make_cost_dataframe
from app.ml.recommendation.config import RecommendationConfig
from app.ml.recommendation.registry import RecommendationRegistry
from app.ml.recommendation.trainer import train_recommendation_model
from app.services.explainability_service import ExplainabilityService


@pytest.fixture()
def panel():
    return make_cost_dataframe(n_days=40, n_resources=2, seed=99)


@pytest.fixture()
def forecast_registry(tmp_path: Path, panel) -> ForecastingRegistry:
    registry = ForecastingRegistry(root=tmp_path / "forecasting")
    cfg = ForecastingConfig(
        version="v1",
        min_train_rows=20,
        xgb_params={
            "n_estimators": 30,
            "max_depth": 3,
            "learning_rate": 0.15,
            "objective": "reg:squarederror",
            "n_jobs": 1,
            "random_state": 0,
        },
    )
    result = train_forecast_model(panel, config=cfg)
    registry.save(result, version="v1", activate=True)
    return registry


@pytest.fixture()
def recommendation_registry(tmp_path: Path, panel) -> RecommendationRegistry:
    registry = RecommendationRegistry(root=tmp_path / "recommendation")
    cfg = RecommendationConfig(
        version="v1",
        min_train_rows=25,
        clf_params={
            "n_estimators": 40,
            "max_depth": 6,
            "class_weight": "balanced",
            "n_jobs": 1,
            "random_state": 0,
        },
        reg_params={"n_estimators": 40, "max_depth": 6, "n_jobs": 1, "random_state": 0},
    )
    result = train_recommendation_model(panel, config=cfg)
    registry.save(result, version="v1", activate=True)
    return registry


@pytest.fixture()
def xai_service(
    tmp_path: Path,
    forecast_registry: ForecastingRegistry,
    recommendation_registry: RecommendationRegistry,
) -> ExplainabilityService:
    return ExplainabilityService(
        store=ExplanationStore(root=tmp_path / "explanations"),
        forecast_registry=forecast_registry,
        recommendation_registry=recommendation_registry,
        config=ExplainabilityConfig(
            max_background_rows=20,
            max_explain_rows=8,
            top_n_features=8,
        ),
    )


def test_explain_forecast_returns_importance_and_plots(
    xai_service: ExplainabilityService, panel
) -> None:
    pytest.importorskip("shap")
    result = xai_service.explain_forecast(panel.head(12), store=True)
    assert result["model_type"] == "forecasting"
    assert result["feature_importance"]
    assert result["instances"]
    assert "id" in result
    assert Path(result["visualizations"]["global_importance"]).exists()
    assert Path(result["visualizations"]["local_explanation"]).exists()
    loaded = xai_service.get_explanation(result["id"])
    assert loaded["id"] == result["id"]


def test_explain_recommendation_returns_probabilities_context(
    xai_service: ExplainabilityService, panel
) -> None:
    pytest.importorskip("shap")
    result = xai_service.explain_recommendation(panel.head(12), store=True)
    assert result["model_type"] == "recommendation"
    assert result["feature_importance"]
    assert result["predictions"]
    assert "probabilities" in result["predictions"][0]
    assert Path(result["visualizations"]["local_explanation"]).exists()


def test_feature_importance_endpoint_shape(xai_service: ExplainabilityService) -> None:
    pytest.importorskip("shap")
    fi = xai_service.feature_importance("forecasting", store=False)
    assert fi["feature_importance_source"] == "shap_mean_abs"
    assert fi["feature_importance"]
    assert fi["feature_importance"][0]["importance"] >= 0


def test_list_and_visualization_path(xai_service: ExplainabilityService, panel) -> None:
    pytest.importorskip("shap")
    result = xai_service.explain_forecast(panel.head(10), store=True)
    listed = xai_service.list_explanations(model_type="forecasting")
    assert any(item["id"] == result["id"] for item in listed)
    path = xai_service.visualization_path(result["id"], "global")
    assert path.exists()
    assert path.suffix == ".png"


def test_store_strips_shap_matrix(tmp_path: Path) -> None:
    store = ExplanationStore(root=tmp_path / "explanations")
    saved = store.save(
        {
            "model_type": "forecasting",
            "model_version": "v1",
            "global_feature_importance": [
                {"feature": "daily_cost", "importance": 0.5, "importance_pct": 1.0}
            ],
            "instances": [
                {
                    "index": 0,
                    "base_value": 1.0,
                    "top_features": [
                        {
                            "feature": "daily_cost",
                            "shap_value": 0.2,
                            "abs_shap": 0.2,
                            "direction": "increases",
                        }
                    ],
                }
            ],
            "shap_matrix": [[0.1, 0.2]],
        },
        render=True,
    )
    assert "shap_matrix" not in saved
    assert (tmp_path / "explanations" / saved["id"] / "explanation.json").exists()
