"""
Unified Model Registry service.

Coordinates:
- PostgreSQL ``model_registry`` rows (metrics, metadata, active status)
- Filesystem Joblib trees under ``saved_models/<family>/vN/``
- Family loaders (forecasting / anomaly / recommendation)

Guarantees:
- Versions are immutable once ``model.joblib`` exists (never overwrite production)
- Exactly one ACTIVE row per family (service-enforced)
- Rollback / switch = activate a prior archived version
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import UUID

import joblib
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging import get_logger
from app.ml.anomaly.registry import AnomalyRegistry
from app.ml.forecasting.registry import ForecastingRegistry
from app.ml.recommendation.registry import RecommendationRegistry
from app.ml.registry.artifacts import (
    artifact_path,
    assert_version_writable,
    list_fs_versions,
    next_fs_version,
    parse_version,
    read_active_pointer,
    write_active_pointer,
)
from app.models.enums import ModelName, ModelStatus
from app.models.model_registry import ModelRegistry

logger = get_logger(__name__)

FAMILY_ALGORITHMS: dict[ModelName, str] = {
    ModelName.FORECASTING: "xgboost_regressor",
    ModelName.ANOMALY: "isolation_forest",
    ModelName.RECOMMENDATION: "random_forest",
}


def _clean_json(obj: Any) -> Any:
    if isinstance(obj, float) and obj != obj:  # NaN
        return None
    if isinstance(obj, dict):
        return {k: _clean_json(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_clean_json(v) for v in obj]
    return obj


class ModelRegistryService:
    """Application-facing model registry (versioning, rollback, load, switch)."""

    def __init__(
        self,
        db: Session | None = None,
        *,
        artifact_root: Path | None = None,
    ) -> None:
        self._db = db
        self._root = artifact_root or Path(settings.ML_ARTIFACT_ROOT)
        self._forecast = ForecastingRegistry(root=self._root / "forecasting")
        self._anomaly = AnomalyRegistry(root=self._root / "anomaly")
        self._recommendation = RecommendationRegistry(root=self._root / "recommendation")

    # ------------------------------------------------------------------ #
    # Discovery
    # ------------------------------------------------------------------ #

    def list_families(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for name in ModelName:
            active = self.get_active(name)
            out.append(
                {
                    "name": name.value,
                    "algorithm": FAMILY_ALGORITHMS.get(name),
                    "active_version": active["version"] if active else None,
                    "versions": self.list_versions(name),
                    "fs_versions": list_fs_versions(name.value, root=self._root),
                }
            )
        return out

    def list_versions(self, name: ModelName | str) -> list[dict[str, Any]]:
        family = self._coerce_name(name)
        rows = self._db_rows(family)
        if rows:
            active = next((r for r in rows if r.status == ModelStatus.ACTIVE), None)
            return [
                self._serialize(r, active_version=active.version if active else None) for r in rows
            ]

        # Filesystem-only fallback (no DB session / empty table)
        versions = list_fs_versions(family.value, root=self._root)
        pointer = read_active_pointer(family.value, root=self._root)
        return [
            {
                "name": family.value,
                "version": v,
                "status": "active" if v == pointer else "archived",
                "algorithm": FAMILY_ALGORITHMS.get(family),
                "artifact_path": str(artifact_path(family.value, v, root=self._root)),
                "metrics": self._read_fs_json(family, v, "metrics.json"),
                "metadata": self._read_fs_json(family, v, "metadata.json"),
                "source": "filesystem",
            }
            for v in versions
        ]

    def get_active(self, name: ModelName | str) -> dict[str, Any] | None:
        family = self._coerce_name(name)
        if self._db is not None:
            row = self._db.scalar(
                select(ModelRegistry).where(
                    ModelRegistry.name == family,
                    ModelRegistry.status == ModelStatus.ACTIVE,
                )
            )
            if row is not None:
                return self._serialize(row, active_version=row.version)

        pointer = read_active_pointer(family.value, root=self._root)
        if pointer is None:
            return None
        return {
            "name": family.value,
            "version": pointer,
            "status": "active",
            "algorithm": FAMILY_ALGORITHMS.get(family),
            "artifact_path": str(artifact_path(family.value, pointer, root=self._root)),
            "metrics": self._read_fs_json(family, pointer, "metrics.json"),
            "metadata": self._read_fs_json(family, pointer, "metadata.json"),
            "source": "filesystem",
        }

    def get_version(self, name: ModelName | str, version: str) -> dict[str, Any]:
        family = self._coerce_name(name)
        parse_version(version)
        if self._db is not None:
            row = self._db.scalar(
                select(ModelRegistry).where(
                    ModelRegistry.name == family,
                    ModelRegistry.version == version,
                )
            )
            if row is not None:
                active = self.get_active(family)
                return self._serialize(row, active_version=active["version"] if active else None)

        path = artifact_path(family.value, version, root=self._root)
        if not path.exists():
            raise FileNotFoundError(f"Unknown model version: {family.value}/{version}")
        pointer = read_active_pointer(family.value, root=self._root)
        return {
            "name": family.value,
            "version": version,
            "status": "active" if version == pointer else "archived",
            "algorithm": FAMILY_ALGORITHMS.get(family),
            "artifact_path": str(path),
            "metrics": self._read_fs_json(family, version, "metrics.json"),
            "metadata": self._read_fs_json(family, version, "metadata.json"),
            "source": "filesystem",
        }

    def get_metrics(self, name: ModelName | str, version: str | None = None) -> dict[str, Any]:
        info = self.get_version(name, version) if version else self.get_active(name)
        if info is None:
            raise FileNotFoundError(f"No active model for {name}")
        return {
            "name": info["name"],
            "version": info["version"],
            "metrics": info.get("metrics") or {},
        }

    def get_metadata(self, name: ModelName | str, version: str | None = None) -> dict[str, Any]:
        info = self.get_version(name, version) if version else self.get_active(name)
        if info is None:
            raise FileNotFoundError(f"No active model for {name}")
        return {
            "name": info["name"],
            "version": info["version"],
            "metadata": info.get("metadata") or info.get("model_metadata") or {},
            "algorithm": info.get("algorithm"),
            "artifact_path": info.get("artifact_path"),
            "status": info.get("status"),
        }

    # ------------------------------------------------------------------ #
    # Register / activate / rollback / switch
    # ------------------------------------------------------------------ #

    def next_version(self, name: ModelName | str) -> str:
        family = self._coerce_name(name)
        fs_next = next_fs_version(family.value, root=self._root)
        if self._db is None:
            return fs_next
        rows = self._db_rows(family)
        if not rows:
            return fs_next
        db_max = max(parse_version(r.version) for r in rows)
        fs_max = parse_version(fs_next) - 1 if fs_next else 0
        return f"v{max(db_max, fs_max) + 1}"

    def ensure_writable(self, name: ModelName | str, version: str) -> None:
        """Raise if registering would overwrite a production artifact or DB row."""
        family = self._coerce_name(name)
        assert_version_writable(family.value, version, root=self._root)
        if self._db is not None:
            existing = self._db.scalar(
                select(ModelRegistry).where(
                    ModelRegistry.name == family,
                    ModelRegistry.version == version,
                )
            )
            if existing is not None:
                raise FileExistsError(
                    f"Refusing to overwrite registry row {family.value}/{version} "
                    f"(status={existing.status.value}). Use a new version."
                )

    def register(
        self,
        *,
        name: ModelName | str,
        version: str,
        algorithm: str,
        artifact_path_str: str,
        metrics: dict[str, Any] | None = None,
        metadata: dict[str, Any] | None = None,
        notes: str | None = None,
        activate: bool = True,
        created_by: UUID | None = None,
        allow_missing_artifact: bool = False,
    ) -> dict[str, Any]:
        """
        Insert a new immutable registry row.

        Never updates an existing ``(name, version)`` — overwrite attempts raise.
        """
        family = self._coerce_name(name)
        parse_version(version)
        path = Path(artifact_path_str)
        if not allow_missing_artifact and not path.exists():
            # Also accept directory containing model.joblib
            candidate = path / "model.joblib" if path.is_dir() else path
            if not candidate.exists():
                raise FileNotFoundError(f"Artifact not found: {artifact_path_str}")
            path = candidate

        # Immutability: never insert a duplicate (name, version) row.
        # Filesystem overwrite is guarded by ensure_writable() *before* Joblib save.
        if self._db is None:
            if activate:
                try:
                    write_active_pointer(family.value, version, root=self._root)
                except FileNotFoundError:
                    logger.warning(
                        "Could not write ACTIVE pointer; artifact path may be custom",
                        extra={"family": family.value, "version": version},
                    )
            return {
                "id": None,
                "name": family.value,
                "version": version,
                "status": "active" if activate else "archived",
                "algorithm": algorithm,
                "artifact_path": str(path),
                "metrics": metrics or {},
                "metadata": metadata or {},
            }

        existing = self._db.scalar(
            select(ModelRegistry).where(
                ModelRegistry.name == family,
                ModelRegistry.version == version,
            )
        )
        if existing is not None:
            raise FileExistsError(
                f"Refusing to overwrite registry row {family.value}/{version} "
                f"(status={existing.status.value}). Use a new version."
            )

        now = datetime.now(UTC)
        if activate:
            self._archive_active(family)

        row = ModelRegistry(
            name=family,
            version=version,
            algorithm=algorithm,
            status=ModelStatus.ACTIVE if activate else ModelStatus.ARCHIVED,
            artifact_path=str(path),
            metrics=_clean_json(metrics or {}),
            model_metadata=_clean_json(metadata or {"family": family.value}),
            training_notes=notes,
            trained_at=now,
            activated_at=now if activate else None,
            created_by=created_by,
        )
        self._db.add(row)
        self._db.flush()

        if activate:
            try:
                write_active_pointer(family.value, version, root=self._root)
            except FileNotFoundError:
                logger.warning(
                    "Could not write ACTIVE pointer; artifact path may be custom",
                    extra={"family": family.value, "version": version},
                )

        logger.info(
            "Registered model",
            extra={"family": family.value, "version": version, "activate": activate},
        )
        return self._serialize(row, active_version=version if activate else None)

    def activate(self, name: ModelName | str, version: str) -> dict[str, Any]:
        """Switch the active production model to ``version`` (model switching)."""
        family = self._coerce_name(name)
        parse_version(version)

        # Prefer family registry activate (updates metadata.json + ACTIVE)
        self._family_activate(family, version)

        if self._db is not None:
            row = self._db.scalar(
                select(ModelRegistry).where(
                    ModelRegistry.name == family,
                    ModelRegistry.version == version,
                )
            )
            if row is None:
                # Sync from filesystem then retry
                self.sync_from_filesystem(family)
                row = self._db.scalar(
                    select(ModelRegistry).where(
                        ModelRegistry.name == family,
                        ModelRegistry.version == version,
                    )
                )
            if row is None:
                raise FileNotFoundError(f"Registry has no row for {family.value}/{version}")

            self._archive_active(family)
            row.status = ModelStatus.ACTIVE
            row.activated_at = datetime.now(UTC)
            self._db.flush()
            return self._serialize(row, active_version=version)

        return self.get_version(family, version)

    def switch(self, name: ModelName | str, version: str) -> dict[str, Any]:
        """Alias for :meth:`activate` — explicit model switching API."""
        return self.activate(name, version)

    def rollback(self, name: ModelName | str) -> dict[str, Any]:
        """
        Roll back to the previous version (by version number).

        Archives the current ACTIVE model and activates ``v(N-1)``.
        """
        family = self._coerce_name(name)
        active = self.get_active(family)
        if active is None:
            raise ValueError(f"No active model to roll back for {family.value}")

        versions = [v["version"] for v in self.list_versions(family)]
        # Prefer numeric order
        versions = sorted(set(versions), key=parse_version)
        current = active["version"]
        if current not in versions:
            versions.append(current)
            versions = sorted(versions, key=parse_version)
        idx = versions.index(current)
        if idx == 0:
            raise ValueError(f"Cannot rollback {family.value}/{current}: no earlier version exists")
        previous = versions[idx - 1]
        logger.info(
            "Rolling back model",
            extra={"family": family.value, "from_version": current, "to_version": previous},
        )
        result = self.activate(family, previous)
        result["rollback_from"] = current
        result["rollback_to"] = previous
        return result

    # ------------------------------------------------------------------ #
    # Loading
    # ------------------------------------------------------------------ #

    def load(self, name: ModelName | str, version: str | None = None) -> dict[str, Any]:
        """
        Load a Joblib inference bundle for the family.

        Returns ``{info, bundle}`` where ``bundle`` is the deserialized artifact.
        """
        family = self._coerce_name(name)
        resolved = version or (self.get_active(family) or {}).get("version")
        if resolved is None:
            raise FileNotFoundError(f"No active model for {family.value}")

        info = self.get_version(family, resolved)
        if family == ModelName.FORECASTING:
            bundle = self._forecast.load(resolved)
        elif family == ModelName.ANOMALY:
            bundle = self._anomaly.load(resolved)
        elif family == ModelName.RECOMMENDATION:
            bundle = self._recommendation.load(resolved)
        else:
            path = Path(info["artifact_path"])
            bundle = joblib.load(path)

        return {
            "info": info,
            "bundle_keys": sorted(str(k) for k in bundle.keys())
            if isinstance(bundle, dict)
            else [],
            "bundle": bundle,
        }

    def load_info(self, name: ModelName | str, version: str | None = None) -> dict[str, Any]:
        """Load metadata without returning the heavyweight bundle."""
        loaded = self.load(name, version)
        return {
            "info": loaded["info"],
            "bundle_keys": loaded["bundle_keys"],
            "loaded": True,
        }

    # ------------------------------------------------------------------ #
    # Sync / health
    # ------------------------------------------------------------------ #

    def sync_from_filesystem(self, name: ModelName | str | None = None) -> dict[str, Any]:
        """Upsert DB rows from filesystem artifacts (never overwrites metrics if row exists)."""
        if self._db is None:
            raise ValueError("Database session required for sync")
        families = [self._coerce_name(name)] if name else list(ModelName)
        created = 0
        skipped = 0
        for family in families:
            for version in list_fs_versions(family.value, root=self._root):
                existing = self._db.scalar(
                    select(ModelRegistry).where(
                        ModelRegistry.name == family,
                        ModelRegistry.version == version,
                    )
                )
                if existing is not None:
                    skipped += 1
                    continue
                metrics = self._read_fs_json(family, version, "metrics.json")
                metadata = self._read_fs_json(family, version, "metadata.json")
                pointer = read_active_pointer(family.value, root=self._root)
                is_active = version == pointer
                if is_active:
                    self._archive_active(family)
                now = datetime.now(UTC)
                self._db.add(
                    ModelRegistry(
                        name=family,
                        version=version,
                        algorithm=str(
                            metadata.get("algorithm") or FAMILY_ALGORITHMS.get(family) or "unknown"
                        ),
                        status=ModelStatus.ACTIVE if is_active else ModelStatus.ARCHIVED,
                        artifact_path=str(artifact_path(family.value, version, root=self._root)),
                        metrics=_clean_json(metrics),
                        model_metadata=_clean_json(metadata),
                        trained_at=now,
                        activated_at=now if is_active else None,
                    )
                )
                created += 1
        self._db.flush()
        return {"created": created, "skipped": skipped, "families": [f.value for f in families]}

    def health(self) -> dict[str, Any]:
        families = self.list_families()
        ready = sum(1 for f in families if f.get("active_version"))
        return {
            "status": "ok" if ready else "not_ready",
            "component": "model_registry",
            "families_ready": ready,
            "families": families,
            "immutable": True,
            "policy": "never_overwrite_production_models",
        }

    # ------------------------------------------------------------------ #
    # Internals
    # ------------------------------------------------------------------ #

    def _coerce_name(self, name: ModelName | str) -> ModelName:
        if isinstance(name, ModelName):
            return name
        try:
            return ModelName(str(name))
        except ValueError as exc:
            raise ValueError(
                f"Unknown model family {name!r}. Expected one of: "
                + ", ".join(m.value for m in ModelName)
            ) from exc

    def _db_rows(self, family: ModelName) -> list[ModelRegistry]:
        if self._db is None:
            return []
        rows = list(
            self._db.scalars(
                select(ModelRegistry)
                .where(ModelRegistry.name == family)
                .order_by(ModelRegistry.version.asc())
            ).all()
        )
        return sorted(rows, key=lambda r: parse_version(r.version))

    def _archive_active(self, family: ModelName) -> None:
        if self._db is None:
            return
        self._db.execute(
            update(ModelRegistry)
            .where(
                ModelRegistry.name == family,
                ModelRegistry.status == ModelStatus.ACTIVE,
            )
            .values(status=ModelStatus.ARCHIVED)
        )

    def _family_activate(self, family: ModelName, version: str) -> None:
        if family == ModelName.FORECASTING:
            self._forecast.activate(version)
        elif family == ModelName.ANOMALY:
            self._anomaly.activate(version)
        elif family == ModelName.RECOMMENDATION:
            self._recommendation.activate(version)
        else:
            write_active_pointer(family.value, version, root=self._root)

    def _read_fs_json(self, family: ModelName, version: str, filename: str) -> dict[str, Any]:
        path = self._root / family.value / version / filename
        if not path.exists():
            return {}
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except json.JSONDecodeError:
            return {}

    def _serialize(
        self,
        row: ModelRegistry,
        *,
        active_version: str | None,
    ) -> dict[str, Any]:
        return {
            "id": str(row.id),
            "name": row.name.value if hasattr(row.name, "value") else str(row.name),
            "version": row.version,
            "algorithm": row.algorithm,
            "status": row.status.value if hasattr(row.status, "value") else str(row.status),
            "active": row.version == active_version or row.status == ModelStatus.ACTIVE,
            "artifact_path": row.artifact_path,
            "metrics": row.metrics or {},
            "metadata": row.model_metadata or {},
            "training_notes": row.training_notes,
            "trained_at": row.trained_at.isoformat() if row.trained_at else None,
            "activated_at": row.activated_at.isoformat() if row.activated_at else None,
            "created_by": str(row.created_by) if row.created_by else None,
            "created_at": row.created_at.isoformat() if getattr(row, "created_at", None) else None,
            "source": "database",
        }
