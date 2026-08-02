"""Tests for ML preprocessing pipeline and versioned registry."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from app.ml.preprocessing.config import PreprocessingConfig
from app.ml.preprocessing.feature_engineering import FeatureEngineer
from app.ml.preprocessing.outliers import OutlierHandler
from app.ml.preprocessing.pipeline import (
    build_preprocessing_pipeline,
    transform_model_matrix,
)
from app.ml.preprocessing.registry import PreprocessingRegistry
from app.ml.preprocessing.sample_data import make_cost_dataframe


@pytest.fixture()
def raw_frame() -> pd.DataFrame:
    return make_cost_dataframe(n_days=45, n_resources=2, seed=7)


def test_feature_engineer_creates_expected_columns(raw_frame: pd.DataFrame) -> None:
    engineer = FeatureEngineer()
    out = engineer.fit_transform(raw_frame)
    for col in (
        "day_of_week",
        "is_weekend",
        "cost_lag_1",
        "cost_lag_7",
        "cost_rolling_mean_7",
        "cost_rolling_std_7",
        "cost_pct_change_1",
        "cpu_cost_ratio",
    ):
        assert col in out.columns


def test_lag_features_do_not_leak_within_entity(raw_frame: pd.DataFrame) -> None:
    engineer = FeatureEngineer(lag_windows=(1,), rolling_windows=(3,))
    out = engineer.fit_transform(raw_frame)
    entity = out[out["resource_id"] == "res-0"].reset_index(drop=True)
    # First row cannot have lag_1
    assert pd.isna(entity.loc[0, "cost_lag_1"])
    # lag_1 equals previous raw cost when previous exists
    if len(entity) > 2 and pd.notna(entity.loc[1, "daily_cost"]):
        # After cleaning path costs may be nan on injected days; find first valid pair
        for i in range(1, len(entity)):
            prev = entity.loc[i - 1, "daily_cost"]
            lag = entity.loc[i, "cost_lag_1"]
            if pd.notna(prev) and pd.notna(lag):
                assert lag == pytest.approx(float(prev))
                break


def test_outlier_handler_clips_spike() -> None:
    frame = pd.DataFrame({"daily_cost": [10.0, 11.0, 10.5, 12.0, 1000.0]})
    handler = OutlierHandler(columns=["daily_cost"], multiplier=1.5, clip=True)
    clipped = handler.fit_transform(frame)
    assert clipped["daily_cost"].max() < 1000.0


def test_full_pipeline_fit_transform(raw_frame: pd.DataFrame) -> None:
    pipeline = build_preprocessing_pipeline(PreprocessingConfig(version="v1"))
    pipeline.fit(raw_frame)
    X, y = transform_model_matrix(pipeline, raw_frame)
    assert y is not None
    assert len(X) == len(raw_frame)
    assert "daily_cost" not in X.columns
    assert "recorded_at" not in X.columns
    assert X.select_dtypes(include=[np.number]).shape[1] > 0
    # One-hot columns for resource_type / region should appear
    assert any(col.startswith("resource_type_") for col in X.columns)


def test_versioned_registry_roundtrip(raw_frame: pd.DataFrame, tmp_path: Path) -> None:
    registry = PreprocessingRegistry(root=tmp_path / "preprocessing")
    pipeline = build_preprocessing_pipeline(PreprocessingConfig(version="v1"))
    pipeline.fit(raw_frame)
    registry.save(
        pipeline,
        version="v1",
        config=PreprocessingConfig(version="v1"),
        metrics={"n_rows": len(raw_frame)},
        activate=True,
        notes="unit-test",
    )

    assert registry.get_active_version() == "v1"
    loaded = registry.load()
    X1, _ = transform_model_matrix(pipeline, raw_frame)
    X2, _ = transform_model_matrix(loaded, raw_frame)
    pd.testing.assert_frame_equal(X1, X2, check_dtype=False)

    # Overwrite protection
    with pytest.raises(FileExistsError):
        registry.save(
            pipeline,
            version="v1",
            config=PreprocessingConfig(version="v1"),
            activate=False,
        )

    # New version + activate
    pipeline2 = build_preprocessing_pipeline(PreprocessingConfig(version="v2"))
    pipeline2.fit(raw_frame)
    registry.save(
        pipeline2,
        version="v2",
        config=PreprocessingConfig(version="v2"),
        activate=True,
    )
    assert registry.get_active_version() == "v2"
    assert registry.read_metadata("v1")["status"] == "archived"
