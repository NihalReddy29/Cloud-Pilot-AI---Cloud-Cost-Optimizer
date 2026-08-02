# ML Preprocessing — CloudPilot AI

## Pipeline order

```text
Raw panel (org/resource/day)
  → Clean          dtypes, dedupe, sort, invalidate negative costs
  → Feature eng.   calendar, lags, rolling, pct-change, cpu_cost_ratio
  → Outliers       IQR winsorize (fit on train only)
  → Impute         median numerics / "unknown" categoricals
  → Encode         one-hot resource_type, region, instance_family
  → Scale          StandardScaler on numerics
  → Drop IDs       recorded_at, organization_id, resource_id
```

## Feature engineering decisions

| Feature | Why |
|---------|-----|
| `day_of_week`, `is_weekend`, `month` | Weekly/monthly seasonality in cloud spend |
| `cost_lag_1`, `cost_lag_7` | Strong autoregressive signal; 7≈same weekday |
| `cost_rolling_mean_7`, `cost_rolling_std_7` | Short-term level + volatility (anomaly cue) |
| `cost_pct_change_1` | Shock / spike detector |
| `cpu_cost_ratio` | Efficiency proxy for rightsizing recommendations |

Leakage controls:
- Lags/rolling use `shift(1)` within each entity
- Rolling stats are entity-grouped (never across resources)
- Train-fit imputer/scaler/outlier bounds reused at transform time

## Versioned Joblib artifacts

```text
saved_models/preprocessing/
  ACTIVE                 # pointer file, e.g. v1
  v1/
    pipeline.joblib
    metadata.json
    metrics.json
  v2/
    ...
```

Versions are never overwritten — bump `vN` and `activate()`.

## Usage

```python
from app.ml.preprocessing import (
    PreprocessingConfig,
    PreprocessingRegistry,
    build_preprocessing_pipeline,
    transform_model_matrix,
)
from app.ml.preprocessing.sample_data import make_cost_dataframe

frame = make_cost_dataframe()
pipe = build_preprocessing_pipeline(PreprocessingConfig(version="v1"))
pipe.fit(frame)

registry = PreprocessingRegistry()
registry.save(pipe, version="v1", config=PreprocessingConfig(version="v1"), activate=True)

X, y = transform_model_matrix(registry.load(), frame)
```
