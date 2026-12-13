"""Sign up / sign in / sign out / profile – phone-number accounts for farmers."""

from __future__ import annotations

import sqlite3
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Request, Response, status

from ..core.config import settings
from ..core.database import get_conn, transaction
from ..core.security import (DUMMY_HASH, create_session_token, hash_password, login_failures, mask_phone,
                             normalize_phone, password_problem, phone_failures, signup_attempts, verify_password)
from .deps import api_error, client_ip, current_user, optional_user
from .schemas import LoginRequest, PasswordChange, ProfileUpdate, SignupRequest

router = APIRouter(prefix="/api/auth", tags=["auth"])

_PASSWORD_MSG = {
    "password_too_short": ("পাসওয়ার্ড কমপক্ষে ৬ অক্ষরের হতে হবে।", "Password must be at least 6 characters."),
    "password_too_long": ("পাসওয়ার্ড খুব লম্বা।", "Password is too long."),
    "password_too_common": ("এই পাসওয়ার্ডটি খুব সহজ – অন্য একটি দিন।", "This password is too easy to guess – choose another."),
}


def _public_user(row: Dict[str, Any]) -> Dict[str, Any]:
    return {"id": row["id"], "name": row["name"], "phone": row["phone"], "phone_masked": mask_phone(row["phone"]),
            "district_id": row["district_id"], "language": row["language"], "created_at": row["created_at"]}


def _set_session(response: Response, user_id: int, token_version: int) -> None:
    response.set_cookie(
        key=settings.session_cookie_name,
        value=create_session_token(user_id, token_version),
        max_age=settings.session_days * 24 * 3600,
        httponly=True,                 # JavaScript can never read the token
        secure=settings.cookie_secure,  # HTTPS-only in production
        samesite="lax",                # blocks cross-site POSTs (CSRF)
        path="/",
    )


def _phone_or_400(raw: str) -> str:
    phone = normalize_phone(raw)
    if not phone:
        raise api_error(status.HTTP_400_BAD_REQUEST, "invalid_phone",
                        "সঠিক মোবাইল নম্বর দিন (যেমন: 01712345678)।",
                        "Enter a valid Bangladeshi mobile number (e.g. 01712345678).")
    return phone


@router.post("/signup", status_code=status.HTTP_201_CREATED)
def signup(body: SignupRequest, request: Request, response: Response):
    ip = client_ip(request)
    if signup_attempts.is_blocked(ip):
        raise api_error(status.HTTP_429_TOO_MANY_REQUESTS, "too_many_signups",
                        "অনেকবার চেষ্টা হয়েছে। কিছুক্ষণ পরে আবার চেষ্টা করুন।",
                        "Too many attempts. Please try again later.")
    signup_attempts.hit(ip)

    phone = _phone_or_400(body.phone)
    problem = password_problem(body.password)
    if problem:
        bn, en = _PASSWORD_MSG[problem]
        raise api_error(status.HTTP_400_BAD_REQUEST, problem, bn, en)

    try:
        with transaction() as conn:
            cur = conn.execute(
                "INSERT INTO users (name, phone, password_hash, district_id) VALUES (?, ?, ?, ?)",
                (body.name.strip(), phone, hash_password(body.password), body.district_id),
            )
            user_id = cur.lastrowid
            row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    except sqlite3.IntegrityError:
        raise api_error(status.HTTP_409_CONFLICT, "phone_taken",
                        "এই নম্বরে আগেই অ্যাকাউন্ট খোলা আছে। লগইন করুন।",
                        "An account with this number already exists. Please sign in.")
    _set_session(response, user_id, 0)
    return {"user": _public_user(dict(row))}


@router.post("/login")
def login(body: LoginRequest, request: Request, response: Response):
    phone = normalize_phone(body.phone) or body.phone.strip()
    key = f"{client_ip(request)}|{phone}"
    if login_failures.is_blocked(key) or phone_failures.is_blocked(phone):
        raise api_error(status.HTTP_429_TOO_MANY_REQUESTS, "too_many_attempts",
                        "অনেকবার ভুল পাসওয়ার্ড দেওয়া হয়েছে। ১৫ মিনিট পরে আবার চেষ্টা করুন।",
                        "Too many wrong attempts. Try again in 15 minutes.")
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE phone = ?", (phone,)).fetchone()
    # Always run a hash check so response time does not reveal whether the number exists.
    ok = verify_password(body.password, row["password_hash"] if row else DUMMY_HASH)
    if not row or not ok:
        login_failures.hit(key)
        phone_failures.hit(phone)
        raise api_error(status.HTTP_401_UNAUTHORIZED, "invalid_credentials",
                        "মোবাইল নম্বর বা পাসওয়ার্ড সঠিক নয়।", "Mobile number or password is incorrect.")
    login_failures.reset(key)
    with transaction() as conn:
        conn.execute("UPDATE users SET last_login_at = datetime('now') WHERE id = ?", (row["id"],))
    _set_session(response, row["id"], row["token_version"])
    return {"user": _public_user(dict(row))}


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie(settings.session_cookie_name, path="/", httponly=True,
                           secure=settings.cookie_secure, samesite="lax")
    return {"ok": True}


@router.get("/me")
def me(user: Optional[Dict[str, Any]] = Depends(optional_user)):
    """Returns {"user": null} when signed out (no 401 noise on every page load)."""
    return {"user": _public_user(user) if user else None}


@router.patch("/me")
def update_me(body: ProfileUpdate, user: Dict[str, Any] = Depends(current_user)):
    fields = body.model_dump(exclude_unset=True)
    for required in ("name", "language"):
        if fields.get(required) is None:
            fields.pop(required, None)
    if fields:
        sets = ", ".join(f"{k} = ?" for k in fields)  # keys come from the schema, not the client
        with transaction() as conn:
            conn.execute(f"UPDATE users SET {sets} WHERE id = ?", (*fields.values(), user["id"]))
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user["id"],)).fetchone()
    return {"user": _public_user(dict(row))}


@router.post("/change-password")
def change_password(body: PasswordChange, response: Response, user: Dict[str, Any] = Depends(current_user)):
    with get_conn() as conn:
        row = conn.execute("SELECT password_hash, token_version FROM users WHERE id = ?", (user["id"],)).fetchone()
    if not verify_password(body.current_password, row["password_hash"]):
        raise api_error(status.HTTP_400_BAD_REQUEST, "wrong_password",
                        "বর্তমান পাসওয়ার্ড সঠিক নয়।", "Current password is incorrect.")
    problem = password_problem(body.new_password)
    if problem:
        bn, en = _PASSWORD_MSG[problem]
        raise api_error(status.HTTP_400_BAD_REQUEST, problem, bn, en)
    new_version = row["token_version"] + 1  # signs out every other device
    with transaction() as conn:
        conn.execute("UPDATE users SET password_hash = ?, token_version = ? WHERE id = ?",
                     (hash_password(body.new_password), new_version, user["id"]))
    _set_session(response, user["id"], new_version)
    return {"ok": True}


@router.delete("/me")
def delete_account(response: Response, user: Dict[str, Any] = Depends(current_user)):
    with transaction() as conn:
        conn.execute("DELETE FROM users WHERE id = ?", (user["id"],))
    response.delete_cookie(settings.session_cookie_name, path="/")
    return {"ok": True}
