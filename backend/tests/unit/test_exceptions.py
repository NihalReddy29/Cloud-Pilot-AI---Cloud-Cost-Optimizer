"""Unit tests — domain exceptions."""

from __future__ import annotations

import pytest
from app.core.exceptions import AppError, ConflictError, NotFoundError, ValidationAppError

pytestmark = pytest.mark.unit


def test_not_found_defaults() -> None:
    err = NotFoundError("missing resource")
    assert err.status_code == 404
    assert err.code == "not_found"
    assert err.message == "missing resource"


def test_conflict_and_validation() -> None:
    conflict = ConflictError("already exists")
    assert conflict.status_code == 409
    verr = ValidationAppError("bad input", details={"field": "email"})
    assert verr.status_code == 422
    assert verr.details == {"field": "email"}


def test_app_error_is_exception() -> None:
    err = AppError("boom", code="custom", status_code=418)
    assert isinstance(err, Exception)
    assert err.message == "boom"
    assert err.status_code == 418
    assert err.code == "custom"
