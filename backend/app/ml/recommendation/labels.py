"""Recommendation action labels and category mapping."""

from __future__ import annotations

from app.models.enums import RecommendationCategory

# Model output classes (user-facing action vocabulary).
RECOMMENDATION_ACTIONS: tuple[str, ...] = (
    "downsize",
    "upsize",
    "reserved_instance",
    "storage_optimization",
)

ACTION_TO_CATEGORY: dict[str, RecommendationCategory] = {
    "downsize": RecommendationCategory.RIGHTSIZING,
    "upsize": RecommendationCategory.RIGHTSIZING,
    "reserved_instance": RecommendationCategory.RESERVED_INSTANCE,
    "storage_optimization": RecommendationCategory.STORAGE,
}

ACTION_TITLES: dict[str, str] = {
    "downsize": "Downsize underutilized compute",
    "upsize": "Upsize constrained compute",
    "reserved_instance": "Purchase reserved instance",
    "storage_optimization": "Optimize storage footprint",
}

ACTION_DESCRIPTIONS: dict[str, str] = {
    "downsize": "CPU and spend patterns suggest the instance is oversized relative to demand.",
    "upsize": "Sustained high utilization indicates the workload may be capacity-constrained.",
    "reserved_instance": "Stable mid-range utilization and cost make a reserved commitment attractive.",
    "storage_optimization": "Storage-heavy or object-storage usage suggests lifecycle / tiering savings.",
}

LABEL_COLUMN = "recommendation_action"
SAVINGS_COLUMN = "estimated_monthly_savings"
