# ML documentation — CloudPilot AI

CloudPilot’s ML stack supports FinOps decisioning: **clean features → train versioned models → infer → explain**.

## Families

| Family | Algorithm (default) | Output | Deep dive |
|--------|---------------------|--------|-----------|
| Preprocessing | sklearn Pipeline | Transformed feature matrix | [ml-preprocessing.md](../architecture/ml-preprocessing.md) |
| Forecasting | XGBoost regressor | Next-period cost + residual CIs | [ml-forecasting.md](../architecture/ml-forecasting.md) |
| Anomaly | Isolation / density style detector | Scores + alert hooks | [ml-anomaly.md](../architecture/ml-anomaly.md) |
| Recommendation | Classifier / ranking over actions | Savings-ranked actions | [ml-recommendation.md](../architecture/ml-recommendation.md) |
| Explainability | SHAP | Local/global feature attributions | [ml-explainability.md](../architecture/ml-explainability.md) |
| Registry | FS + DB | Activate / switch / rollback | [model-registry.md](../architecture/model-registry.md) |

## Artifact layout

```text
backend/saved_models/
  forecasting/
    ACTIVE          # e.g. v2
    v1/ model.joblib  metrics.json  metadata.json
    v2/ …
  anomaly/
  recommendation/
  preprocessing/
```

Rules:

- Versions are **immutable** (never overwrite `vN`)
- `ACTIVE` pointer selects production inference version
- Optional sync into `model_registry` table for auditability

`ML_ARTIFACT_ROOT` (default `saved_models`) controls the root path (absolute in production containers).

## Training & inference (API)

All under `/api/v1` (auth required for mutating ops):

| Action | Forecast | Anomaly | Recommendations |
|--------|----------|---------|-----------------|
| Train | `POST /forecast/train` | `POST /anomalies/train` | `POST /recommendations/train` |
| Predict | `POST /forecast/predict` | `POST /anomalies/predict` | `POST /recommendations/predict` |
| List models | `GET …/models` | same | same |
| Activate | `POST …/models/activate` | same | same |
| Evaluation | `GET …/evaluation` | same | same |

Explain:

- `POST /explain/forecast`
- `POST /explain/recommendations`
- `GET /explain/feature-importance/{model_type}`

Unified registry: `/api/v1/models/…` (register, sync, activate, switch, rollback, load).

## Hourly pipeline

Celery Beat runs collect → ML → cache refresh → alerts → reports.  
See [celery.md](../architecture/celery.md) and `POST /api/v1/jobs/pipeline`.

## Feature engineering (summary)

Preprocessing pipeline stages (order matters):

1. Clean / type coerce  
2. Feature engineering (lags, rolling stats, calendar)  
3. Outlier handling  
4. Imputation  
5. Encoding  
6. Scaling  

Sample panel generator: `app.ml.preprocessing.sample_data`.

## Evaluation metrics

| Family | Typical metrics |
|--------|-----------------|
| Forecast | MAE, RMSE, MAPE, R², residual σ |
| Anomaly | Precision/recall @ threshold, score distributions |
| Recommendation | Accuracy / F1 on labeled actions, savings lift proxies |

Metrics are stored in `metrics.json` beside each version and exposed via evaluation endpoints / registry.

## Local training sketch

```bash
cd backend
# ensure deps + sample data
python -c "from app.ml.preprocessing.sample_data import write_sample_dataset; print(write_sample_dataset())"

# Prefer API or service entrypoints used by Celery tasks:
# ForecastService / AnomalyService / RecommendationService
```

## Production notes

- Share `model_data` volume between API and Celery workers  
- Pin dependency versions (`requirements.prod.txt`)  
- Roll forward with new `vN` + activate; use registry **rollback** for quick revert  
- SHAP can be CPU-heavy — prefer async jobs for bulk explain  
