"""
Model Registry API — versioning, active model, rollback, load, switch.

Endpoints:
- GET    /api/v1/models
- GET    /api/v1/models/{name}
- GET    /api/v1/models/{name}/active
- GET    /api/v1/models/{name}/versions/{version}
- GET    /api/v1/models/{name}/versions/{version}/metrics
- GET    /api/v1/models/{name}/versions/{version}/metadata
- POST   /api/v1/models/{name}/activate
- POST   /api/v1/models/{name}/switch
- POST   /api/v1/models/{name}/rollback
- POST   /api/v1/models/{name}/load
- POST   /api/v1/models/register
- POST   /api/v1/models/sync
- GET    /api/v1/models/next-version/{name}
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.dependencies.auth import AdminUser, CurrentUser
from app.schemas.model_registry import ModelActivateRequest, ModelRegisterRequest
from app.services.model_registry_service import ModelRegistryService

router = APIRouter()


def get_model_registry_service(db: Session = Depends(get_db)) -> ModelRegistryService:
    return ModelRegistryService(db=db)


@router.get("")
def list_model_families(
    _user: CurrentUser,
    service: ModelRegistryService = Depends(get_model_registry_service),
) -> dict[str, object]:
    """List all model families with active version and version inventory."""
    families = service.list_families()
    return {"count": len(families), "families": families}


@router.post("/register")
def register_model(
    body: ModelRegisterRequest,
    admin: AdminUser,
    service: ModelRegistryService = Depends(get_model_registry_service),
) -> dict[str, object]:
    """Register a new immutable version (refuses overwrite)."""
    try:
        return service.register(
            name=body.name,
            version=body.version,
            algorithm=body.algorithm,
            artifact_path_str=body.artifact_path,
            metrics=body.metrics,
            metadata=body.metadata,
            notes=body.notes,
            activate=body.activate,
            created_by=admin.id,
        )
    except FileExistsError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/sync")
def sync_registry(
    _admin: AdminUser,
    service: ModelRegistryService = Depends(get_model_registry_service),
) -> dict[str, object]:
    """Scan filesystem artifacts and create missing DB rows (never overwrites)."""
    try:
        return service.sync_from_filesystem()
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/next-version/{name}")
def next_version(
    name: str,
    _user: CurrentUser,
    service: ModelRegistryService = Depends(get_model_registry_service),
) -> dict[str, object]:
    try:
        return {"name": name, "next_version": service.next_version(name)}
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/{name}")
def list_versions(
    name: str,
    _user: CurrentUser,
    service: ModelRegistryService = Depends(get_model_registry_service),
) -> dict[str, object]:
    try:
        versions = service.list_versions(name)
        active = service.get_active(name)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return {
        "name": name,
        "active_version": active["version"] if active else None,
        "count": len(versions),
        "versions": versions,
    }


@router.get("/{name}/active")
def get_active_model(
    name: str,
    _user: CurrentUser,
    service: ModelRegistryService = Depends(get_model_registry_service),
) -> dict[str, object]:
    try:
        active = service.get_active(name)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    if active is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No active model for {name}",
        )
    return active


@router.get("/{name}/versions/{version}")
def get_version(
    name: str,
    version: str,
    _user: CurrentUser,
    service: ModelRegistryService = Depends(get_model_registry_service),
) -> dict[str, object]:
    try:
        return service.get_version(name, version)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/{name}/versions/{version}/metrics")
def get_metrics(
    name: str,
    version: str,
    _user: CurrentUser,
    service: ModelRegistryService = Depends(get_model_registry_service),
) -> dict[str, object]:
    try:
        return service.get_metrics(name, version)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/{name}/versions/{version}/metadata")
def get_metadata(
    name: str,
    version: str,
    _user: CurrentUser,
    service: ModelRegistryService = Depends(get_model_registry_service),
) -> dict[str, object]:
    try:
        return service.get_metadata(name, version)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/{name}/activate")
def activate_model(
    name: str,
    body: ModelActivateRequest,
    _admin: AdminUser,
    service: ModelRegistryService = Depends(get_model_registry_service),
) -> dict[str, object]:
    """Promote a version to ACTIVE (archives the previous active)."""
    try:
        return service.activate(name, body.version)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/{name}/switch")
def switch_model(
    name: str,
    body: ModelActivateRequest,
    _admin: AdminUser,
    service: ModelRegistryService = Depends(get_model_registry_service),
) -> dict[str, object]:
    """Explicit model switching (same as activate)."""
    try:
        return service.switch(name, body.version)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/{name}/rollback")
def rollback_model(
    name: str,
    _admin: AdminUser,
    service: ModelRegistryService = Depends(get_model_registry_service),
) -> dict[str, object]:
    """Roll back to the previous version number."""
    try:
        return service.rollback(name)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/{name}/load")
def load_model(
    name: str,
    _user: CurrentUser,
    version: str | None = None,
    service: ModelRegistryService = Depends(get_model_registry_service),
) -> dict[str, object]:
    """
    Load the model artifact into memory and return info + bundle keys.

    The heavyweight bundle itself is not serialized over JSON.
    """
    try:
        return service.load_info(name, version=version)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
