# Anomaly detection — Isolation Forest — CloudPilot AI

## Goal

Flag unusual daily cloud cost / utilization patterns with a versioned **Isolation Forest**, persist hits as `Alert` rows (`alert_type=anomaly`), and expose train / predict / threshold APIs.

## Pipeline

```text
Raw panel
  → temporal split (last 20% by recorded_at)
  → preprocessing (lags/rolling/encode/scale; daily_cost kept as a feature)
  → IsolationForest.fit(train)
  → holdout evaluation with injected cost spikes (precision / recall / F1 / ROC-AUC)
  → save Joblib under saved_models/anomaly/vN/
  → AnomalyPredictor → optional Alert persistence
```

## Why Isolation Forest

- Unsupervised — FinOps streams rarely have dense labeled anomalies
- Handles mixed tabular features after the shared preprocessor
- `contamination` gives an explicit expected outlier rate operators can tune

## Thresholds explained

| Knob | Meaning |
|------|---------|
| **contamination** | Fit-time expected outlier fraction (default `0.05`). Higher ⇒ more points labeled anomaly. |
| **decision_offset** (`model.offset_`) | Cutoff on sklearn `decision_function`. Values **below** offset ⇒ anomaly (`predict == -1`). |
| **score_threshold** | `anomaly_score = logistic(-decision)` evaluated at the offset. Flag when `anomaly_score ≥ score_threshold`. |
| **severity bands** | Based on margin below the offset: low → medium → high → critical. |

### Tuning

- Too many false alarms → lower `contamination` (e.g. `0.01–0.03`) and retrain
- Missing real spikes → raise `contamination` (e.g. `0.08–0.15`) or check feature coverage
- Always re-check holdout F1 / ROC-AUC after changing thresholds

See `GET /api/v1/anomalies/thresholds`.

## Evaluation

Holdout rows receive **synthetic cost spikes** (`eval_spike_multiplier`, `eval_spike_fraction`) so we can report supervised metrics without production labels:

| Metric | Interpretation |
|--------|----------------|
| **Precision** | Of flagged points, share that were injected spikes |
| **Recall** | Of injected spikes, share caught |
| **F1** | Balance of precision and recall |
| **ROC-AUC** | Ranking quality of `anomaly_score` |

## Artifacts

```text
saved_models/anomaly/
  ACTIVE
  vN/
    model.joblib      # model, preprocessor, feature_names, thresholds, config
    metrics.json
    metadata.json
```

Versions are never overwritten.

## Storage

Flagged rows are stored as `alerts` with:

- `alert_type = anomaly`
- `metric_value` = daily cost
- `threshold_value` = score threshold
- `metadata` = scores, model version, resource id, timestamp

## API

| Method | Path | Auth | Purpose |
|--------|------|------|---------|
| POST | `/api/v1/anomalies/train` | Admin | Train, evaluate, version |
| POST | `/api/v1/anomalies/predict` | User | Score (+ optional `store=true`) |
| GET | `/api/v1/anomalies` | User | List stored anomaly alerts |
| GET | `/api/v1/anomalies/models` | User | List versions |
| POST | `/api/v1/anomalies/models/activate` | Admin | Promote / rollback |
| GET | `/api/v1/anomalies/thresholds` | User | Threshold explanations |
| GET | `/api/v1/anomalies/evaluation` | User | Metric explanations |
| GET | `/api/v1/health/ml` | Public | Includes anomaly readiness |

## Entry points

- `app.ml.anomaly.train_anomaly_model`
- `app.ml.anomaly.AnomalyRegistry`
- `app.ml.anomaly.AnomalyPredictor`
- `app.services.anomaly_service.AnomalyService`
