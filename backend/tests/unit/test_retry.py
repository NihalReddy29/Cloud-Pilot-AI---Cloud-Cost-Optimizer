"""Unit tests — retry backoff helpers."""

from __future__ import annotations

import pytest
from app.core.retry import compute_backoff, retry_call, with_retry

pytestmark = pytest.mark.unit


def test_compute_backoff_bounded() -> None:
    delay = compute_backoff(3, base=0.1, maximum=1.0)
    assert 0 <= delay <= 1.0


def test_retry_call_eventually_succeeds() -> None:
    attempts = {"n": 0}

    def flaky() -> str:
        attempts["n"] += 1
        if attempts["n"] < 3:
            raise ConnectionError("boom")
        return "ok"

    assert retry_call(flaky, retries=5, retry_exceptions=(ConnectionError,)) == "ok"
    assert attempts["n"] == 3


def test_retry_decorator() -> None:
    attempts = {"n": 0}

    @with_retry(retries=3, retry_exceptions=(TimeoutError,))
    def flaky() -> int:
        attempts["n"] += 1
        if attempts["n"] < 2:
            raise TimeoutError("slow")
        return 42

    assert flaky() == 42
    assert attempts["n"] == 2
