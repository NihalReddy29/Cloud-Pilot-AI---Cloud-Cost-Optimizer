# Explainable AI (SHAP) — CloudPilot AI

## Goal

Explain **forecasts** (XGBoost) and **recommendations** (Random Forest) with **SHAP TreeExplainer**:

- Local instance contributions
- Global feature importance (`mean(|SHAP|)`)
- PNG visualizations
- Durable storage under `saved_models/explanations/`
- Optional embed into `Forecast.features_snapshot.shap` / `Recommendation.explanation.shap`

## How SHAP is used

| Model | Explainer | Output |
|-------|-----------|--------|
| XGBoost regressor | `TreeExplainer` | SHAP → predicted next-day cost |
| RF classifier | `TreeExplainer` | SHAP for the **predicted class** |

Global importance = average absolute SHAP across explained rows. Local plots show signed contributions (green ↑ / red ↓).

## Artifacts

```text
saved_models/explanations/
  index.jsonl
  {explanation_id}/
    explanation.json
    global_importance.png
    local_explanation.png
```

## API

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/api/v1/explain/forecast` | SHAP for forecasting model |
| POST | `/api/v1/explain/recommendations` | SHAP for recommendation model |
| GET | `/api/v1/explain/feature-importance/{model_type}` | Importance only |
| GET | `/api/v1/explain` | List stored explanations |
| GET | `/api/v1/explain/{id}` | Load JSON payload |
| GET | `/api/v1/explain/{id}/visualizations/{kind}` | PNG (`global` / `local`) |

`model_type` ∈ `forecasting` | `recommendation`.

## Reading importance

Higher `mean(|SHAP|)` ⇒ the feature moved predictions more on average. Direction on a local plot tells whether that feature pushed the forecast/action score up or down relative to the base value.

## Entry points

- `app.ml.explainability.explain_tree_model`
- `app.ml.explainability.ExplanationStore`
- `app.services.explainability_service.ExplainabilityService`
