# Cost Forecasting (XGBoost) — CloudPilot AI

## Goal

Predict **next-day cloud cost** per organization/resource from a daily FinOps panel, with versioned artifacts and residual-based confidence intervals.

## Pipeline

```text
Raw panel
  → next-day target (target_cost = daily_cost.shift(-1) within entity)
  → temporal split (last 20% by recorded_at — never shuffled)
  → preprocessing pipeline (lags/rolling/encode/scale; daily_cost kept as a feature)
  → XGBRegressor fit
  → holdout evaluation (MAE / RMSE / MAPE / R² + residual σ)
  → save Joblib bundle under saved_models/forecasting/vN/
  → activate via ACTIVE pointer (+ optional model_registry row)
  → ForecastPredictor / ForecastService.predict
```

## Why XGBoost Regressor

- Strong tabular baseline for mixed numeric + one-hot FinOps features
- Handles non-linear interactions (weekday × lag, CPU × cost)
- Fast enough for hourly Celery inference jobs

## Artifacts

```text
saved_models/forecasting/
  ACTIVE              # e.g. v1
  v1/
    model.joblib      # {model, preprocessor, feature_names, residual_mean/std, config}
    metrics.json      # holdout + train metrics
    metadata.json     # algorithm, status, paths
```

Versions are **never overwritten**. Bump `vN` or call `next_version()`.

## Confidence metrics

| Field | Meaning |
|-------|---------|
| `predicted_cost` | Point forecast (clipped ≥ $0) |
| `lower_80` / `upper_80` | ≈ ±1.28 · residual_std around the point |
| `lower_95` / `upper_95` | ≈ ±1.96 · residual_std (normal residual assumption) |
| `confidence_score` | `1 / (1 + residual_std / max(|ŷ|, 1))` ∈ (0, 1] |
| `residual_std` | Holdout residual standard deviation used for intervals |

Intervals are **not** conformal / Bayesian posteriors — they are a practical residual band calibrated on the temporal holdout.

## Evaluation explained

| Metric | Interpretation for FinOps |
|--------|---------------------------|
| **MAE** | Average absolute $ miss — easiest budget language (“off by ~$X/day”) |
| **RMSE** | Same units as MAE but weights large spike misses more heavily |
| **MAPE** | Scale-free % error on rows with \|actual\| ≥ $1 (skips free-tier noise) |
| **R²** | Variance explained vs predicting mean cost on the holdout window |
| **train vs test MAE** | Large gap ⇒ overfitting; retune depth / regularization |
| **residual_mean / residual_std** | Bias + scale for prediction intervals at serve time |

**Split discipline:** only a forward holdout is used. Random K-fold would leak future cost patterns into training and inflate metrics.

**Target discipline:** labels are next-day costs computed **inside each temporal fold** after cleaning (so the holdout day’s cost never becomes a training label at the split boundary). Lag features use day-t `daily_cost` only.

## API

| Method | Path | Auth | Purpose |
|--------|------|------|---------|
| POST | `/api/v1/forecast/train` | Admin | Train, evaluate, version, activate |
| POST | `/api/v1/forecast/predict` | User | Point + interval forecasts |
| GET | `/api/v1/forecast/models` | User | List versions + metrics |
| POST | `/api/v1/forecast/models/activate` | Admin | Rollback / promote version |
| GET | `/api/v1/forecast/evaluation` | User | Metric explanations |
| GET | `/api/v1/health/ml` | Public | Active model readiness |

Train with empty `records` + `use_sample_data=true` to fit on the synthetic panel (local demo / CI).

## Service entry points

- `app.ml.forecasting.train_forecast_model` — pure ML train/eval
- `app.ml.forecasting.ForecastingRegistry` — filesystem versioning
- `app.ml.forecasting.ForecastPredictor` — load + score
- `app.services.forecast_service.ForecastService` — API/job orchestration + DB registry mirror
