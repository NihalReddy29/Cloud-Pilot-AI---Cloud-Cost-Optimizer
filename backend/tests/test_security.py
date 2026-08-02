"""Unit tests for password hashing and JWT helpers."""

from __future__ import annotations

import uuid

import pytest
from app.core.security import (
    create_access_token,
    create_refresh_token_value,
    decode_access_token,
    hash_password,
    hash_token,
    verify_password,
)
from jose import JWTError


def test_password_hash_and_verify() -> None:
    hashed = hash_password("SecurePass1")
    assert hashed != "SecurePass1"
    assert verify_password("SecurePass1", hashed)
    assert not verify_password("wrong", hashed)


def test_access_token_roundtrip() -> None:
    user_id = uuid.uuid4()
    org_id = uuid.uuid4()
    token = create_access_token(
        subject=user_id,
        organization_id=org_id,
        role="admin",
    )
    payload = decode_access_token(token)
    assert payload["sub"] == str(user_id)
    assert payload["org"] == str(org_id)
    assert payload["role"] == "admin"
    assert payload["type"] == "access"


def test_decode_rejects_garbage() -> None:
    with pytest.raises(JWTError):
        decode_access_token("not.a.jwt")


def test_refresh_token_hash_is_stable() -> None:
    raw = create_refresh_token_value()
    assert hash_token(raw) == hash_token(raw)
    assert len(hash_token(raw)) == 64
