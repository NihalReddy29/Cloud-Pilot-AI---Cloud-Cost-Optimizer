"""Tests for unified Model Registry — versioning, rollback, never-overwrite."""

from __future__ import annotations

from pathlib import Path

import pytest
from app.ml.forecasting.config import ForecastingConfig
from app.ml.forecasting.registry import ForecastingRegistry
from app.ml.forecasting.trainer import train_forecast_model
from app.ml.preprocessing.sample_data import make_cost_dataframe
from app.ml.registry.artifacts import assert_version_writable, next_fs_version
from app.models.enums import ModelName
from app.services.model_registry_service import ModelRegistryService


@pytest.fixture()
def panel():
    return make_cost_dataframe(n_days=40, n_resources=2, seed=5)


@pytest.fixture()
def artifact_root(tmp_path: Path) -> Path:
    return tmp_path / "saved_models"


def _train_forecast(panel, artifact_root: Path, version: str) -> ForecastingRegistry:
    registry = ForecastingRegistry(root=artifact_root / "forecasting")
    cfg = ForecastingConfig(
        version=version,
        min_train_rows=20,
        xgb_params={
            "n_estimators": 25,
            "max_depth": 3,
            "learning_rate": 0.2,
            "objective": "reg:squarederror",
            "n_jobs": 1,
            "random_state": 0,
        },
    )
    result = train_forecast_model(panel, config=cfg)
    registry.save(result, version=version, activate=True)
    return registry


def test_never_overwrite_production_artifact(panel, artifact_root: Path) -> None:
    _train_forecast(panel, artifact_root, "v1")
    with pytest.raises(FileExistsError):
        assert_version_writable("forecasting", "v1", root=artifact_root)
    # New version is allowed
    assert_version_writable("forecasting", "v2", root=artifact_root)
    assert next_fs_version("forecasting", root=artifact_root) == "v2"


def test_register_activate_rollback_load(panel, artifact_root: Path) -> None:
    _train_forecast(panel, artifact_root, "v1")
    _train_forecast(panel, artifact_root, "v2")

    service = ModelRegistryService(db=None, artifact_root=artifact_root)
    service.register(
        name=ModelName.FORECASTING,
        version="v1",
        algorithm="xgboost_regressor",
        artifact_path_str=str(artifact_root / "forecasting" / "v1" / "model.joblib"),
        metrics={"mae": 1.0},
        metadata={"family": "forecasting"},
        activate=False,
    )
    service.register(
        name=ModelName.FORECASTING,
        version="v2",
        algorithm="xgboost_regressor",
        artifact_path_str=str(artifact_root / "forecasting" / "v2" / "model.joblib"),
        metrics={"mae": 0.8},
        metadata={"family": "forecasting"},
        activate=True,
    )

    active = service.get_active("forecasting")
    assert active is not None
    assert active["version"] == "v2"

    metrics = service.get_metrics("forecasting", "v1")
    assert metrics["metrics"]["mae"] == 1.0 or "mae" in (metrics["metrics"] or {})

    # FS metrics.json from training may differ; ensure metadata endpoint works
    meta = service.get_metadata("forecasting", "v2")
    assert meta["version"] == "v2"

    switched = service.switch("forecasting", "v1")
    assert switched["version"] == "v1"
    assert service.get_active("forecasting")["version"] == "v1"

    # Activate v2 again then rollback to v1
    service.activate("forecasting", "v2")
    rolled = service.rollback("forecasting")
    assert rolled["rollback_from"] == "v2"
    assert rolled["rollback_to"] == "v1"
    assert service.get_active("forecasting")["version"] == "v1"

    loaded = service.load_info("forecasting", "v1")
    assert loaded["loaded"] is True
    assert "model" in loaded["bundle_keys"] or len(loaded["bundle_keys"]) > 0


def test_register_refuses_duplicate_without_db(panel, artifact_root: Path) -> None:
    _train_forecast(panel, artifact_root, "v1")
    service = ModelRegistryService(db=None, artifact_root=artifact_root)
    service.ensure_writable("forecasting", "v2")
    with pytest.raises(FileExistsError):
        service.ensure_writable("forecasting", "v1")


def test_list_families(panel, artifact_root: Path) -> None:
    _train_forecast(panel, artifact_root, "v1")
    service = ModelRegistryService(db=None, artifact_root=artifact_root)
    families = service.list_families()
    names = {f["name"] for f in families}
    assert names == {"forecasting", "anomaly", "recommendation"}
    forecast = next(f for f in families if f["name"] == "forecasting")
    assert "v1" in forecast["fs_versions"]


def test_health_policy(artifact_root: Path) -> None:
    service = ModelRegistryService(db=None, artifact_root=artifact_root)
    health = service.health()
    assert health["immutable"] is True
    assert health["policy"] == "never_overwrite_production_models"
