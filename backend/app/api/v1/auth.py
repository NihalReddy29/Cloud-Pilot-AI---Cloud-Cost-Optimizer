"""
Authentication API routes.

POST /api/v1/auth/register
POST /api/v1/auth/login
POST /api/v1/auth/refresh
POST /api/v1/auth/logout
POST /api/v1/auth/logout-all
GET  /api/v1/auth/me
GET  /api/v1/auth/admin/ping   (admin-only protected example)
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.dependencies.auth import AdminUser, CurrentUser
from app.schemas.auth import (
    AuthResponse,
    LoginRequest,
    LogoutRequest,
    MessageResponse,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.services.auth_service import AuthService

router = APIRouter()


def _client_meta(request: Request) -> tuple[str | None, str | None]:
    user_agent = request.headers.get("user-agent")
    ip_address = request.client.host if request.client else None
    return user_agent, ip_address


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register organization and owner account",
)
def register(
    payload: RegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> AuthResponse:
    """Public signup — creates tenant org + OWNER (admin) user."""
    user_agent, ip_address = _client_meta(request)
    return AuthService(db).register(
        payload,
        user_agent=user_agent,
        ip_address=ip_address,
    )


@router.post(
    "/login",
    response_model=AuthResponse,
    summary="Login with email and password",
)
def login(
    payload: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> AuthResponse:
    """Issue access + refresh tokens for a valid user."""
    user_agent, ip_address = _client_meta(request)
    return AuthService(db).login(
        payload,
        user_agent=user_agent,
        ip_address=ip_address,
    )


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Refresh access token",
)
def refresh(
    payload: RefreshRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Rotate refresh token and return a new token pair."""
    user_agent, ip_address = _client_meta(request)
    return AuthService(db).refresh(
        payload.refresh_token,
        user_agent=user_agent,
        ip_address=ip_address,
    )


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="Logout (revoke refresh token)",
)
def logout(
    payload: LogoutRequest,
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Revoke the provided refresh token."""
    AuthService(db).logout(payload.refresh_token)
    return MessageResponse(message="Logged out successfully")


@router.post(
    "/logout-all",
    response_model=MessageResponse,
    summary="Logout from all sessions",
)
def logout_all(
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Revoke all refresh tokens for the authenticated user."""
    count = AuthService(db).logout_all(current_user)
    return MessageResponse(message=f"Revoked {count} session(s)")


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Current authenticated user",
)
def me(current_user: CurrentUser) -> UserResponse:
    """Protected route — any authenticated user (User RBAC)."""
    return UserResponse.model_validate(current_user)


@router.get(
    "/admin/ping",
    response_model=MessageResponse,
    summary="Admin-only health check",
)
def admin_ping(admin: AdminUser) -> MessageResponse:
    """Protected route — Admin RBAC (owner or admin roles)."""
    return MessageResponse(message=f"Admin access granted for {admin.email}")
