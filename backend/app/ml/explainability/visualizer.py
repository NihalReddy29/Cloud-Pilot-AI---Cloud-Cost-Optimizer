"""
Matplotlib visualizations for SHAP explanations (Agg backend — no display).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

# Headless-safe backend before pyplot import
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402


def render_global_importance_bar(
    importance_rows: list[dict[str, Any]],
    *,
    title: str,
    output_path: Path,
) -> Path:
    """Horizontal bar chart of global mean(|SHAP|) feature importance."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if not importance_rows:
        fig, ax = plt.subplots(figsize=(8, 3))
        ax.text(0.5, 0.5, "No feature importance", ha="center", va="center")
        ax.axis("off")
        fig.savefig(output_path, dpi=120, bbox_inches="tight")
        plt.close(fig)
        return output_path

    labels = [r["feature"] for r in reversed(importance_rows)]
    values = [float(r["importance"]) for r in reversed(importance_rows)]

    fig, ax = plt.subplots(figsize=(9, max(3.5, 0.35 * len(labels) + 1)))
    ax.barh(labels, values, color="#1f6feb")
    ax.set_xlabel("mean(|SHAP value|)")
    ax.set_title(title)
    ax.grid(axis="x", alpha=0.25)
    fig.tight_layout()
    fig.savefig(output_path, dpi=130, bbox_inches="tight")
    plt.close(fig)
    return output_path


def render_local_waterfall_bar(
    instance: dict[str, Any],
    *,
    title: str,
    output_path: Path,
    top_n: int = 12,
) -> Path:
    """
    Local explanation bar chart (waterfall-style signed contributions).

    Positive SHAP pushes the prediction up; negative pushes it down.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    top = list(instance.get("top_features") or [])[:top_n]
    if not top:
        fig, ax = plt.subplots(figsize=(8, 3))
        ax.text(0.5, 0.5, "No local SHAP values", ha="center", va="center")
        ax.axis("off")
        fig.savefig(output_path, dpi=120, bbox_inches="tight")
        plt.close(fig)
        return output_path

    # Plot smallest abs at top so largest effects sit near the baseline visually
    top_sorted = sorted(top, key=lambda r: abs(float(r["shap_value"])))
    labels = [r["feature"] for r in top_sorted]
    values = [float(r["shap_value"]) for r in top_sorted]
    colors = ["#2da44e" if v >= 0 else "#cf222e" for v in values]

    fig, ax = plt.subplots(figsize=(9, max(3.5, 0.35 * len(labels) + 1.2)))
    ax.barh(labels, values, color=colors)
    ax.axvline(0, color="#57606a", linewidth=0.8)
    base = instance.get("base_value")
    ax.set_xlabel("SHAP value (contribution)")
    subtitle = f"base={base:.4f}" if isinstance(base, (int, float)) else ""
    ax.set_title(f"{title}\n{subtitle}".strip())
    ax.grid(axis="x", alpha=0.25)
    fig.tight_layout()
    fig.savefig(output_path, dpi=130, bbox_inches="tight")
    plt.close(fig)
    return output_path


def render_explanation_plots(
    explanation: dict[str, Any],
    *,
    output_dir: Path,
    local_index: int = 0,
    top_n: int = 12,
) -> dict[str, str]:
    """Write global + local PNGs; return relative-friendly absolute paths."""
    output_dir.mkdir(parents=True, exist_ok=True)
    model_type = explanation.get("model_type", "model")
    global_path = output_dir / "global_importance.png"
    local_path = output_dir / "local_explanation.png"

    render_global_importance_bar(
        explanation.get("global_feature_importance") or [],
        title=f"SHAP global importance — {model_type}",
        output_path=global_path,
    )

    instances = explanation.get("instances") or []
    idx = min(max(local_index, 0), max(len(instances) - 1, 0)) if instances else 0
    if instances:
        render_local_waterfall_bar(
            instances[idx],
            title=f"SHAP local explanation — {model_type} [row {idx}]",
            output_path=local_path,
            top_n=top_n,
        )
    else:
        render_local_waterfall_bar(
            {"top_features": [], "base_value": 0.0},
            title=f"SHAP local explanation — {model_type}",
            output_path=local_path,
            top_n=top_n,
        )

    return {
        "global_importance": str(global_path),
        "local_explanation": str(local_path),
    }
