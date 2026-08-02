"""Unit tests — forecast analytics helpers."""

from __future__ import annotations

import pytest
from app.services.forecast_analytics_service import _linear_slope, _mean, _stdev

pytestmark = pytest.mark.unit


def test_mean_empty_and_values() -> None:
    assert _mean([]) is None
    assert _mean([2.0, 4.0, 6.0]) == 4.0


def test_stdev_requires_two_points() -> None:
    assert _stdev([1.0]) is None
    value = _stdev([2.0, 4.0])
    assert value is not None
    assert value == pytest.approx(1.41421356, rel=1e-5)


def test_linear_slope_increasing() -> None:
    slope = _linear_slope([1.0, 2.0, 3.0, 4.0])
    assert slope is not None
    assert slope == pytest.approx(1.0)
    assert _linear_slope([5.0]) is None
