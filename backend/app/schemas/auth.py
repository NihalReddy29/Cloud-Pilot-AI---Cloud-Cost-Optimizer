"""Authentication and user Pydantic schemas."""

from __future__ import annotations

import re
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models.enums import UserRole

_SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


class RegisterRequest(BaseModel):
    """Self-service signup: creates an organization + owner (admin) user."""

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=255)
    organization_name: str = Field(min_length=1, max_length=255)
    organization_slug: str = Field(min_length=2, max_length=100)

    @field_validator("organization_slug")
    @classmethod
    def validate_slug(cls, value: str) -> str:
        slug = value.strip().lower()
        if not _SLUG_RE.match(slug):
            raise ValueError(
                "organization_slug must be lowercase alphanumeric with optional hyphens"
            )
        return slug

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, value: str) -> str:
        if value.isdigit() or value.isalpha():
            raise ValueError("password must include letters and numbers")
        return value


class LoginRequest(BaseModel):
    """Email/password login payload."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    """Exchange a refresh token for a new token pair."""

    refresh_token: str = Field(min_length=20)


class LogoutRequest(BaseModel):
    """Revoke a refresh token (logout)."""

    refresh_token: str = Field(min_length=20)


class TokenResponse(BaseModel):
    """OAuth2-style token response."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    role: UserRole


class UserResponse(BaseModel):
    """Public user profile returned by auth endpoints."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    full_name: str
    role: UserRole
    organization_id: uuid.UUID
    is_active: bool
    last_login_at: datetime | None = None
    created_at: datetime


class AuthResponse(BaseModel):
    """Combined register/login response with tokens + user."""

    user: UserResponse
    tokens: TokenResponse


class MessageResponse(BaseModel):
    """Simple acknowledgement payload."""

    message: str
