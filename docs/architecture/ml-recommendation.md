# Recommendation Model (Random Forest) — CloudPilot AI

## Goal

Suggest FinOps actions with a **Random Forest classifier** (class probabilities) and estimate **monthly savings** with a paired **Random Forest regressor**. Surface **feature importance** so operators understand *why*.

## Predicted actions

| Action | DB category | Intent |
|--------|-------------|--------|
| `downsize` | `rightsizing` | Oversized / low-utilization compute |
| `upsize` | `rightsizing` | Sustained high utilization |
| `reserved_instance` | `reserved_instance` | Stable mid-range workload → RI |
| `storage_optimization` | `storage` | Storage-heavy / S3 footprint |

Each prediction also returns:

- `probabilities` — `predict_proba` for every action (sums ≈ 1)
- `confidence` — max class probability
- `estimated_monthly_savings` — regressor output (USD / month, ≥ 0)

## Pipeline

```text
Raw panel
  → temporal split
  → clean → weak FinOps labels (CPU / cost / storage / type)
  → feature eng / encode / scale (daily_cost kept)
  → RandomForestClassifier + RandomForestRegressor
  → holdout accuracy / macro-F1 + savings MAE/RMSE/R²
  → save Joblib + feature_importance.json
  → RecommendationPredictor (+ optional DB persist)
```

## Feature importance explained

Importances come from the **classifier** (`feature_importances_` = mean decrease in impurity / Gini):

- Higher ⇒ the feature was used more often in informative splits
- Rankings are **directional, not causal** (correlated features can share credit)
- API returns top-N rows with a short FinOps gloss per feature name

Typical drivers:

| Feature | Why it matters |
|---------|----------------|
| `cpu_utilization` / `cpu_cost_ratio` | Separates downsize vs upsize |
| `daily_cost` + lags / rolling | Savings magnitude + RI eligibility |
| `storage_gb` / `resource_type_s3` | Storage optimization |
| `cost_rolling_std_7` | Volatile spend resists RI commits |

See `GET /api/v1/recommendations/feature-importance`.

## Evaluation

| Metric | Role |
|--------|------|
| Accuracy / macro-F1 | Action quality (macro balances rare upsizes) |
| Per-class P/R/F1 | Spot weak actions |
| Savings MAE / RMSE / R² | Dollar estimate quality |

Labels for demos/CI are **weak-supervision rules** on cleaned rows; swap in analyst-approved labels when available.

## Artifacts

```text
saved_models/recommendation/
  ACTIVE
  vN/
    model.joblib
    metrics.json
    metadata.json
    feature_importance.json
```

## API

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/api/v1/recommendations/train` | Train + importance |
| POST | `/api/v1/recommendations/predict` | Actions + probabilities + savings |
| GET | `/api/v1/recommendations` | Stored rows |
| GET | `/api/v1/recommendations/feature-importance` | Importance explanation |
| GET | `/api/v1/recommendations/evaluation` | Metric guide |
| GET | `/api/v1/health/ml` | Includes recommendation readiness |

## Entry points

- `app.ml.recommendation.train_recommendation_model`
- `app.ml.recommendation.RecommendationRegistry`
- `app.ml.recommendation.RecommendationPredictor`
- `app.services.recommendation_service.RecommendationService`
