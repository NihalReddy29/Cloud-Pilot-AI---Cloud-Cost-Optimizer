"""
Shared helpers for versioned ML artifact directories.

Invariant: never overwrite an existing ``model.joblib`` (production immutability).
"""

from __future__ import annotations

import re
from pathlib import Path

from app.core.config import settings

_VERSION_RE = re.compile(r"^v\d+$")


def parse_version(version: str) -> int:
    if not _VERSION_RE.match(version):
        raise ValueError("version must look like v1, v2, …")
    return int(version[1:])


def format_version(n: int) -> str:
    if n < 1:
        raise ValueError("version number must be >= 1")
    return f"v{n}"


def family_root(family: str, *, root: Path | None = None) -> Path:
    base = root or Path(settings.ML_ARTIFACT_ROOT)
    path = base / family
    path.mkdir(parents=True, exist_ok=True)
    return path


def version_dir(family: str, version: str, *, root: Path | None = None) -> Path:
    parse_version(version)
    return family_root(family, root=root) / version


def artifact_path(family: str, version: str, *, root: Path | None = None) -> Path:
    return version_dir(family, version, root=root) / "model.joblib"


def assert_version_writable(family: str, version: str, *, root: Path | None = None) -> Path:
    """
    Raise ``FileExistsError`` if a production artifact already exists.

    Call this before any train/save so models are never overwritten.
    """
    path = artifact_path(family, version, root=root)
    if path.exists():
        raise FileExistsError(
            f"Refusing to overwrite production model {family}/{version} at {path}. "
            "Bump the version (e.g. next_version) and register a new artifact."
        )
    return path


def list_fs_versions(family: str, *, root: Path | None = None) -> list[str]:
    base = family_root(family, root=root)
    versions = [p.name for p in base.iterdir() if p.is_dir() and _VERSION_RE.match(p.name)]
    return sorted(versions, key=parse_version)


def next_fs_version(family: str, *, root: Path | None = None) -> str:
    versions = list_fs_versions(family, root=root)
    if not versions:
        return "v1"
    return format_version(max(parse_version(v) for v in versions) + 1)


def read_active_pointer(family: str, *, root: Path | None = None) -> str | None:
    pointer = family_root(family, root=root) / "ACTIVE"
    if not pointer.exists():
        return None
    version = pointer.read_text(encoding="utf-8").strip()
    return version or None


def write_active_pointer(family: str, version: str, *, root: Path | None = None) -> None:
    parse_version(version)
    if not artifact_path(family, version, root=root).exists():
        raise FileNotFoundError(f"Cannot activate missing artifact: {family}/{version}")
    (family_root(family, root=root) / "ACTIVE").write_text(version, encoding="utf-8")
