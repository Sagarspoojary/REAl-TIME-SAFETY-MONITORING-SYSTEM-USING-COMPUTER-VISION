"""
SentinelAI - Authentication API Routes
Handles Firebase ID token exchange, session inspection, and logout.
"""

import logging

from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from database import upsert_oauth_user
from ..auth import verify_firebase_token

logger = logging.getLogger("sentinel.routes.auth")
router = APIRouter(tags=["auth"])


class TokenLoginRequest(BaseModel):
    id_token: str


def require_user(request: Request) -> dict:
    """Shared session guard for protected API routes."""
    user = request.session.get("user")
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session authentication required.",
        )
    return user


@router.post("/api/auth/session-login")
@router.post("/api/session-login", include_in_schema=False)
async def session_login(payload: TokenLoginRequest, request: Request):
    """Verify Firebase ID token, sync user to SQLite, and establish cookie session."""
    try:
        user_info = verify_firebase_token(payload.id_token)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc

    email = user_info.get("email", "")
    name = user_info.get("name") or "Security Operator"
    provider = user_info.get("provider", "firebase")

    try:
        upsert_oauth_user(email=email, name=name, provider=provider)
    except Exception as exc:
        logger.warning("Database user sync notice: %s", exc)

    session_user = {
        "uid": user_info.get("uid"),
        "email": email,
        "name": name,
        "provider": provider,
    }
    request.session["user"] = session_user
    return JSONResponse(content={"status": "ok", "user": session_user})


@router.get("/api/auth/me")
async def get_me(request: Request):
    """Return the currently authenticated user session, or 401."""
    user = require_user(request)
    return JSONResponse(content={"user": user})


@router.post("/api/auth/logout")
@router.get("/logout", include_in_schema=False)
async def logout(request: Request):
    """Clear the authenticated session cookie."""
    request.session.clear()
    return JSONResponse(content={"status": "ok"})
