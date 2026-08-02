"""
Authentication middleware.

Soft-auth middleware: if an `Authorization: Bearer` header is present,
decode the access token and attach identity claims to `request.state`.

Hard enforcement (401/403) is done via FastAPI dependencies on protected
routes — this keeps public routes (health, login, register) open while
still giving downstream handlers early access to auth context.
"""

from __future__ import annotations

from collections.abc import Callable

from jose import JWTError
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.core.logging import get_logger
from app.core.security import decode_access_token

logger = get_logger(__name__)


class AuthenticationMiddleware(BaseHTTPMiddleware):
    """Parse Bearer JWT and populate `request.state` when valid."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        request.state.user = None
        request.state.user_id = None
        request.state.access_token = None
        request.state.token_payload = None

        authorization = request.headers.get("Authorization")
        if authorization and authorization.lower().startswith("bearer "):
            token = authorization.split(" ", 1)[1].strip()
            request.state.access_token = token
            try:
                payload = decode_access_token(token)
                request.state.token_payload = payload
                request.state.user_id = payload.get("sub")
            except JWTError:
                # Invalid token is ignored here; protected deps will reject.
                logger.debug("Invalid access token presented to middleware")

        return await call_next(request)
