"""Unit tests — pagination helpers."""

from __future__ import annotations

import pytest
from app.api.pagination import Page, PaginationParams

pytestmark = pytest.mark.unit


def test_pagination_offset_limit() -> None:
    params = PaginationParams(page=3, page_size=25)
    assert params.offset == 50
    assert params.limit == 25


def test_page_meta_has_next_prev() -> None:
    page = Page.from_parts(
        [{"id": 1}, {"id": 2}],
        total=5,
        pagination=PaginationParams(page=1, page_size=2),
    )
    assert page.meta.total == 5
    assert page.meta.total_pages == 3
    assert page.meta.has_next is True
    assert page.meta.has_prev is False

    page2 = Page.from_parts(
        [{"id": 3}],
        total=5,
        pagination=PaginationParams(page=3, page_size=2),
    )
    assert page2.meta.has_next is False
    assert page2.meta.has_prev is True


def test_page_empty_total() -> None:
    page = Page.from_parts([], total=0, pagination=PaginationParams(page=1, page_size=20))
    assert page.meta.total_pages == 0
    assert page.items == []
