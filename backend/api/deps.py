"""Request dependencies: current user from the session cookie, client IP, error helper."""

from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import Depends, HTTPException, Request, status

from ..core.config import settings
from ..core.database import get_conn
from ..core.security import decode_session_token


def api_error(status_code: int, code: str, message_bn: str, message_en: str) -> HTTPException:
    """Uniform bilingual error body: {"detail": {"code", "message_bn", "message_en"}}."""
    return HTTPException(status_code=status_code,
                         detail={"code": code, "message_bn": message_bn, "message_en": message_en})


def client_ip(request: Request) -> str:
    # uvicorn --proxy-headers already resolves X-Forwarded-For from the trusted proxy (Render),
    # so we never parse a client-controlled header ourselves.
    return request.client.host if request.client else "unknown"


def _user_from_request(request: Request) -> Optional[Dict[str, Any]]:
    token = request.cookies.get(settings.session_cookie_name)
    if not token:
        return None
    claims = decode_session_token(token)
    if not claims:
        return None
    try:
        user_id = int(claims["sub"])
    except (KeyError, ValueError):
        return None
    with get_conn() as conn:
        row = conn.execute(
            "SELECT id, name, phone, district_id, language, token_version, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
    if row is None or row["token_version"] != claims.get("tv"):
        return None
    return dict(row)


def optional_user(request: Request) -> Optional[Dict[str, Any]]:
    return _user_from_request(request)


def current_user(user: Optional[Dict[str, Any]] = Depends(optional_user)) -> Dict[str, Any]:
    if user is None:
        raise api_error(status.HTTP_401_UNAUTHORIZED, "not_authenticated",
                        "অনুগ্রহ করে আগে লগইন করুন।", "Please sign in first.")
    return user
