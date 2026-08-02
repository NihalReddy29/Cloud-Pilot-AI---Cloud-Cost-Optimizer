"""
Authentication business logic.

Routes stay thin: validation + HTTP mapping live in the API layer;
password hashing, JWT issuance, and refresh-token lifecycle live here.
"""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import (
    access_token_expires_in_seconds,
    create_access_token,
    create_refresh_token_value,
    hash_password,
    hash_token,
    refresh_token_expires_at,
    verify_password,
)
from app.models.enums import UserRole
from app.models.user import User
from app.repositories.organization_repository import OrganizationRepository
from app.repositories.refresh_token_repository import RefreshTokenRepository
from app.repositories.user_repository import UserRepository
from app.schemas.auth import (
    AuthResponse,
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)


class AuthService:
    """Register / login / refresh / logout orchestration."""

    def __init__(self, db: Session) -> None:
        self._db = db
        self._users = UserRepository(db)
        self._organizations = OrganizationRepository(db)
        self._refresh_tokens = RefreshTokenRepository(db)

    def register(
        self,
        payload: RegisterRequest,
        *,
        user_agent: str | None = None,
        ip_address: str | None = None,
    ) -> AuthResponse:
        """Create organization + owner user, then issue tokens."""
        if self._users.get_by_email(payload.email):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email is already registered",
            )
        if self._organizations.get_by_slug(payload.organization_slug):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Organization slug is already taken",
            )

        organization = self._organizations.create(
            name=payload.organization_name,
            slug=payload.organization_slug,
            billing_email=str(payload.email).lower(),
        )
        user = self._users.create(
            organization_id=organization.id,
            email=str(payload.email),
            hashed_password=hash_password(payload.password),
            full_name=payload.full_name,
            role=UserRole.OWNER,
        )
        self._users.touch_last_login(user)
        tokens = self._issue_token_pair(
            user,
            user_agent=user_agent,
            ip_address=ip_address,
        )
        self._db.commit()
        self._db.refresh(user)
        return AuthResponse(user=UserResponse.model_validate(user), tokens=tokens)

    def login(
        self,
        payload: LoginRequest,
        *,
        user_agent: str | None = None,
        ip_address: str | None = None,
    ) -> AuthResponse:
        """Authenticate with email/password and issue tokens."""
        user = self._users.get_by_email(str(payload.email))
        if user is None or not verify_password(payload.password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is inactive",
            )

        self._users.touch_last_login(user)
        tokens = self._issue_token_pair(
            user,
            user_agent=user_agent,
            ip_address=ip_address,
        )
        self._db.commit()
        self._db.refresh(user)
        return AuthResponse(user=UserResponse.model_validate(user), tokens=tokens)

    def refresh(
        self,
        refresh_token: str,
        *,
        user_agent: str | None = None,
        ip_address: str | None = None,
    ) -> TokenResponse:
        """
        Rotate refresh token and issue a new access token.

        Old refresh token is revoked (one-time use rotation).
        """
        stored = self._refresh_tokens.get_by_hash(hash_token(refresh_token))
        if stored is None or not stored.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token",
            )
        if stored.expires_at < datetime.now(UTC):
            self._refresh_tokens.revoke(stored)
            self._db.commit()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token expired",
            )

        user = self._users.get_by_id(stored.user_id)
        if user is None or not user.is_active:
            self._refresh_tokens.revoke(stored)
            self._db.commit()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found or inactive",
            )

        self._refresh_tokens.revoke(stored)
        tokens = self._issue_token_pair(
            user,
            user_agent=user_agent,
            ip_address=ip_address,
        )
        self._db.commit()
        return tokens

    def logout(self, refresh_token: str) -> None:
        """Revoke the provided refresh token if it exists."""
        stored = self._refresh_tokens.get_by_hash(hash_token(refresh_token))
        if stored is not None and stored.is_active:
            self._refresh_tokens.revoke(stored)
            self._db.commit()

    def logout_all(self, user: User) -> int:
        """Revoke every active refresh token for the user."""
        count = self._refresh_tokens.revoke_all_for_user(user.id)
        self._db.commit()
        return count

    def _issue_token_pair(
        self,
        user: User,
        *,
        user_agent: str | None,
        ip_address: str | None,
    ) -> TokenResponse:
        access_token = create_access_token(
            subject=user.id,
            organization_id=user.organization_id,
            role=user.role.value,
        )
        refresh_token = create_refresh_token_value()
        self._refresh_tokens.create(
            user_id=user.id,
            token_hash=hash_token(refresh_token),
            expires_at=refresh_token_expires_at(),
            user_agent=user_agent,
            ip_address=ip_address,
        )
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=access_token_expires_in_seconds(),
            role=user.role,
        )
