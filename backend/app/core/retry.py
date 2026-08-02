"""Retry helpers with exponential backoff + jitter (no extra dependencies)."""

from __future__ import annotations

import random
import time
from collections.abc import Callable
from functools import wraps
from typing import ParamSpec, TypeVar

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

P = ParamSpec("P")
R = TypeVar("R")

DEFAULT_RETRY_EXCEPTIONS: tuple[type[BaseException], ...] = (
    ConnectionError,
    TimeoutError,
    OSError,
)


def compute_backoff(
    attempt: int,
    *,
    base: float | None = None,
    maximum: float | None = None,
) -> float:
    """Exponential backoff with full jitter (AWS-style)."""
    base_delay = settings.RETRY_BASE_DELAY_SECONDS if base is None else base
    max_delay = settings.RETRY_MAX_DELAY_SECONDS if maximum is None else maximum
    ceiling = min(max_delay, base_delay * (2 ** max(0, attempt - 1)))
    return random.uniform(0, ceiling)


def retry_call(
    func: Callable[P, R],
    *args: P.args,
    **kwargs: P.kwargs,
) -> R:
    """
    Invoke ``func`` with retries.

    Keyword-only controls (stripped before calling ``func``):
      retries, retry_exceptions, on_retry
    """
    retries = int(kwargs.pop("retries", settings.RETRY_MAX_ATTEMPTS))  # type: ignore[arg-type]
    retry_exceptions: tuple[type[BaseException], ...] = kwargs.pop(  # type: ignore[assignment]
        "retry_exceptions",
        DEFAULT_RETRY_EXCEPTIONS,
    )
    on_retry: Callable[[BaseException, int], None] | None = kwargs.pop("on_retry", None)  # type: ignore[assignment]

    attempt = 1
    while True:
        try:
            return func(*args, **kwargs)
        except retry_exceptions as exc:
            if attempt >= retries:
                raise
            delay = compute_backoff(attempt)
            if on_retry is not None:
                on_retry(exc, attempt)
            else:
                logger.warning(
                    "Retrying after error",
                    extra={
                        "attempt": attempt,
                        "retries": retries,
                        "delay_seconds": round(delay, 3),
                        "error": str(exc),
                        "func": getattr(func, "__name__", repr(func)),
                    },
                )
            time.sleep(delay)
            attempt += 1


def with_retry(
    *,
    retries: int | None = None,
    retry_exceptions: tuple[type[BaseException], ...] = DEFAULT_RETRY_EXCEPTIONS,
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Decorator applying :func:`retry_call`."""

    def decorator(func: Callable[P, R]) -> Callable[P, R]:
        @wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            return retry_call(
                func,
                *args,
                retries=retries or settings.RETRY_MAX_ATTEMPTS,
                retry_exceptions=retry_exceptions,
                **kwargs,
            )

        return wrapper

    return decorator
