"""Explainable AI — SHAP explanations for forecasts and recommendations."""

from app.ml.explainability.config import ExplainabilityConfig
from app.ml.explainability.shap_engine import explain_tree_model, mean_abs_importance, require_shap
from app.ml.explainability.store import ExplanationStore
from app.ml.explainability.visualizer import render_explanation_plots

__all__ = [
    "ExplainabilityConfig",
    "ExplanationStore",
    "explain_tree_model",
    "mean_abs_importance",
    "render_explanation_plots",
    "require_shap",
]
