"""
Persist SHAP explanation payloads and visualization artifacts.

Layout:

    saved_models/explanations/
      index.jsonl
      {explanation_id}/
        explanation.json
        global_importance.png
        local_explanation.png
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from app.core.config import settings
from app.core.logging import get_logger
from app.ml.explainability.visualizer import render_explanation_plots

logger = get_logger(__name__)


class ExplanationStore:
    """Filesystem store for SHAP explanations + plot PNGs."""

    def __init__(self, root: Path | None = None) -> None:
        self.root = root or Path(settings.ML_ARTIFACT_ROOT) / "explanations"
        self.root.mkdir(parents=True, exist_ok=True)
        self.index_path = self.root / "index.jsonl"

    def save(
        self,
        payload: dict[str, Any],
        *,
        explanation_id: str | None = None,
        local_index: int = 0,
        top_n: int = 12,
        render: bool = True,
    ) -> dict[str, Any]:
        """
        Persist explanation JSON (and optional plots).

        Strips non-JSON ``shap_matrix`` before writing.
        """
        eid = explanation_id or str(uuid4())
        target = self.root / eid
        target.mkdir(parents=True, exist_ok=True)

        record = dict(payload)
        record.pop("shap_matrix", None)
        record["id"] = eid
        record["stored_at"] = datetime.now(UTC).isoformat()
        record["artifact_dir"] = str(target)

        if render:
            paths = render_explanation_plots(
                record,
                output_dir=target,
                local_index=local_index,
                top_n=top_n,
            )
            record["visualizations"] = paths
        else:
            record.setdefault("visualizations", {})

        (target / "explanation.json").write_text(
            json.dumps(record, indent=2, default=str),
            encoding="utf-8",
        )
        self._append_index(
            {
                "id": eid,
                "model_type": record.get("model_type"),
                "model_version": record.get("model_version"),
                "stored_at": record["stored_at"],
                "path": str(target / "explanation.json"),
            }
        )
        logger.info(
            "Stored SHAP explanation", extra={"id": eid, "model_type": record.get("model_type")}
        )
        return record

    def load(self, explanation_id: str) -> dict[str, Any]:
        path = self.root / explanation_id / "explanation.json"
        if not path.exists():
            raise FileNotFoundError(f"Explanation not found: {explanation_id}")
        return json.loads(path.read_text(encoding="utf-8"))

    def list_recent(
        self, *, limit: int = 50, model_type: str | None = None
    ) -> list[dict[str, Any]]:
        if not self.index_path.exists():
            return []
        rows: list[dict[str, Any]] = []
        for line in self.index_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError:
                continue
            if model_type and item.get("model_type") != model_type:
                continue
            rows.append(item)
        return list(reversed(rows[-limit:]))

    def visualization_path(self, explanation_id: str, kind: str) -> Path:
        mapping = {
            "global": "global_importance.png",
            "global_importance": "global_importance.png",
            "local": "local_explanation.png",
            "local_explanation": "local_explanation.png",
            "waterfall": "local_explanation.png",
        }
        filename = mapping.get(kind)
        if filename is None:
            raise ValueError(f"Unknown visualization kind: {kind}")
        path = self.root / explanation_id / filename
        if not path.exists():
            raise FileNotFoundError(f"Visualization not found: {path}")
        return path

    def _append_index(self, entry: dict[str, Any]) -> None:
        with self.index_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry) + "\n")
