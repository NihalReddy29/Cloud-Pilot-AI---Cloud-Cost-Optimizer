"""
FastAPI authentication / authorization dependencies.

Use these on protected routes:

    current_user: Annotated[User, Depends(get_current_user)]
    admin: Annotated[User, Depends(require_admin)]
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.database.session import get_db
from app.models.enums import UserRole
from app.models.user import User
from app.repositories.user_repository import UserRepository

bearer_scheme = HTTPBearer(auto_error=False)

ADMIN_ROLES = frozenset({UserRole.OWNER, UserRole.ADMIN})
USER_ROLES = frozenset({UserRole.OWNER, UserRole.ADMIN, UserRole.ANALYST, UserRole.VIEWER})


def _unauthorized(detail: str = "Could not validate credentials") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def _extract_bearer_token(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None,
) -> str | None:
    """Prefer explicit Authorization header; fall back to middleware state."""
    if credentials and credentials.scheme.lower() == "bearer":
        return credentials.credentials
    token = getattr(request.state, "access_token", None)
    return token if isinstance(token, str) else None


def get_current_user(
    request: Request,
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ] = None,
    db: Session = Depends(get_db),
) -> User:
    """
    Resolve the authenticated user from a JWT access token.

    Required for all protected "User" routes.
    """
    token = _extract_bearer_token(request, credentials)
    if not token:
        raise _unauthorized("Not authenticated")

    try:
        payload = decode_access_token(token)
        user_id = uuid.UUID(str(payload["sub"]))
    except (JWTError, ValueError, KeyError) as exc:
        raise _unauthorized() from exc

    user = UserRepository(db).get_by_id(user_id)
    if user is None or not user.is_active:
        raise _unauthorized("User not found or inactive")

    request.state.user = user
    request.state.user_id = user.id
    return user


def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    """Alias kept for readability on route signatures."""
    return current_user


def require_roles(*allowed_roles: UserRole) -> Callable[..., User]:
    """Factory dependency that enforces one of the given roles."""

    allowed = frozenset(allowed_roles)

    def _dependency(
        current_user: Annotated[User, Depends(get_current_user)],
    ) -> User:
        if current_user.role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return current_user

    return _dependency


require_user = require_roles(*USER_ROLES)
require_admin = require_roles(*ADMIN_ROLES)

CurrentUser = Annotated[User, Depends(get_current_user)]
AdminUser = Annotated[User, Depends(require_admin)]
AuthenticatedUser = Annotated[User, Depends(require_user)]
