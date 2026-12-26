"""Email-based authentication and cookie sessions using Python stdlib (scrypt)."""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import Request, Response

from . import storage

SESSION_COOKIE = "moodyai_session"
SESSION_DAYS = 30
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def normalize_email(email: str) -> str:
    return (email or "").strip().lower()


def validate_email(email: str) -> str:
    cleaned = normalize_email(email)
    if not cleaned or len(cleaned) > 254 or not EMAIL_RE.match(cleaned):
        raise ValueError("Please enter a valid email address.")
    return cleaned


def hash_password(password: str) -> str:
    if len(password) < 6:
        raise ValueError("Password must be at least 6 characters long.")
    salt = secrets.token_bytes(16)
    dk = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1, dklen=32)
    return f"scrypt${salt.hex()}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        scheme, salt_hex, dk_hex = stored_hash.split("$", 2)
        if scheme != "scrypt":
            return False
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(dk_hex)
        actual = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1, dklen=32)
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def public_user(user: dict[str, Any]) -> dict[str, Any]:
    email = str(user.get("email") or "")
    is_guest = bool(user.get("is_guest")) or email.endswith("@guest.local")
    return {
        "id": user["id"],
        "email": email,
        "display_name": "Guest" if is_guest else user["display_name"],
        "is_admin": bool(user.get("is_admin")) and not is_guest,
        "is_guest": is_guest,
        "created_at": user["created_at"],
    }


def create_guest_user() -> dict[str, Any]:
    tag = secrets.token_hex(6)
    email = f"guest_{tag}@guest.local"
    pw_hash = f"guest${secrets.token_hex(16)}"
    return storage.create_user(email=email, display_name="Guest", password_hash=pw_hash, is_guest=True)


def _is_https_request(request: Request) -> bool:
    proto = (request.headers.get("x-forwarded-proto") or "").lower()
    return proto == "https" or request.url.scheme == "https"


def set_session_cookie(response: Response, request: Request, token: str) -> None:
    response.set_cookie(
        key=SESSION_COOKIE,
        value=token,
        max_age=SESSION_DAYS * 86400,
        httponly=True,
        samesite="lax",
        secure=_is_https_request(request),
        path="/",
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(key=SESSION_COOKIE, path="/")


def create_session(user_id: str) -> str:
    token = secrets.token_urlsafe(32)
    expires_at = (datetime.now(timezone.utc) + timedelta(days=SESSION_DAYS)).isoformat()
    storage.create_session(token, user_id, expires_at)
    return token


def get_current_user(request: Request) -> dict[str, Any] | None:
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        return None
    user = storage.get_user_by_session(token)
    return public_user(user) if user else None
