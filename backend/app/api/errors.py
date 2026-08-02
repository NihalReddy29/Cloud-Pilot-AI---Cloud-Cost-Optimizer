"""
Global exception handlers — consistent JSON error envelopes.
"""

from __future__ import annotations

from typing import Any
from uuid import uuid4

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.exceptions import AppError, ConflictError, NotFoundError
from app.core.logging import get_logger
from app.observability.metrics import HTTP_EXCEPTIONS

logger = get_logger(__name__)


def _request_id(request: Request) -> str:
    existing = request.headers.get("X-Request-ID")
    return existing or str(uuid4())


def _json_safe(value: Any) -> Any:
    """Recursively coerce values so JSONResponse can serialize them."""
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, dict):
        return {str(k): _json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(v) for v in value]
    if isinstance(value, BaseException):
        return str(value)
    return str(value)


def error_response(
    *,
    status_code: int,
    error: str,
    code: str,
    details: Any = None,
    request_id: str | None = None,
) -> JSONResponse:
    body = {
        "error": error,
        "code": code,
        "details": _json_safe(details),
        "request_id": request_id,
    }
    headers = {"X-Request-ID": request_id} if request_id else None
    return JSONResponse(status_code=status_code, content=body, headers=headers)


def register_exception_handlers(app: FastAPI) -> None:
    """Attach handlers for AppError, validation, HTTP, and unhandled exceptions."""

    @app.exception_handler(AppError)
    async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
        rid = _request_id(request)
        return error_response(
            status_code=exc.status_code,
            error=exc.message,
            code=exc.code,
            details=exc.details,
            request_id=rid,
        )

    @app.exception_handler(FileNotFoundError)
    async def file_not_found_handler(request: Request, exc: FileNotFoundError) -> JSONResponse:
        rid = _request_id(request)
        return error_response(
            status_code=status.HTTP_404_NOT_FOUND,
            error=str(exc) or "Not found",
            code=NotFoundError.code,
            request_id=rid,
        )

    @app.exception_handler(FileExistsError)
    async def file_exists_handler(request: Request, exc: FileExistsError) -> JSONResponse:
        rid = _request_id(request)
        return error_response(
            status_code=status.HTTP_409_CONFLICT,
            error=str(exc) or "Conflict",
            code=ConflictError.code,
            request_id=rid,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        rid = _request_id(request)
        return error_response(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            error="Request validation failed",
            code="validation_error",
            details=exc.errors(),
            request_id=rid,
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        rid = _request_id(request)
        detail = exc.detail
        message = detail if isinstance(detail, str) else "HTTP error"
        return error_response(
            status_code=exc.status_code,
            error=message,
            code="http_error",
            details=detail if not isinstance(detail, str) else None,
            request_id=rid,
        )

    @app.exception_handler(Exception)
    async def unhandled_handler(request: Request, exc: Exception) -> JSONResponse:
        rid = _request_id(request)
        HTTP_EXCEPTIONS.labels(exception_type=type(exc).__name__).inc()
        logger.exception(
            "Unhandled error", extra={"request_id": rid, "path": str(request.url.path)}
        )
        return error_response(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            error="Internal server error",
            code="internal_error",
            details=None,
            request_id=rid,
        )
