"""Authentication and user persistence service using SQLite, PBKDF2, and HMAC-SHA256 tokens."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path

from app.config import get_settings

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class AuthError(ValueError):
    """Base authentication error with HTTP status code."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _get_conn() -> sqlite3.Connection:
    db_path: Path = get_settings().auth_db_path
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    conn.commit()
    return conn


def _hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200_000)
    return f"{base64.b64encode(salt).decode()}${base64.b64encode(digest).decode()}"


def _verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt_b64, digest_b64 = stored_hash.split("$", 1)
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(digest_b64)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200_000)
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode((data + padding).encode("ascii"))


def create_access_token(user_id: int, email: str, name: str) -> str:
    settings = get_settings()
    header = _b64url_encode(json.dumps({"alg": "HS256", "typ": "JWT"}).encode("utf-8"))
    exp = int(time.time()) + settings.auth_token_expire_hours * 3600
    payload = _b64url_encode(
        json.dumps({"sub": str(user_id), "email": email, "name": name, "exp": exp}).encode("utf-8")
    )
    signing_input = f"{header}.{payload}".encode("ascii")
    sig = hmac.new(settings.auth_secret_key.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{header}.{payload}.{_b64url_encode(sig)}"


def decode_access_token(token: str) -> dict:
    settings = get_settings()
    try:
        parts = token.strip().split(".")
        if len(parts) != 3:
            raise AuthError("Invalid authentication token.", status_code=401)
        header_b64, payload_b64, sig_b64 = parts
        signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
        expected_sig = hmac.new(
            settings.auth_secret_key.encode("utf-8"), signing_input, hashlib.sha256
        ).digest()
        actual_sig = _b64url_decode(sig_b64)
        if not hmac.compare_digest(expected_sig, actual_sig):
            raise AuthError("Invalid authentication token.", status_code=401)
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            raise AuthError("Your session has expired. Please sign in again.", status_code=401)
        return payload
    except AuthError:
        raise
    except Exception as exc:
        raise AuthError("Invalid authentication token.", status_code=401) from exc


def register_user(name: str, email: str, password: str) -> dict:
    clean_name = name.strip()
    clean_email = email.strip().lower()
    if len(clean_name) < 2 or len(clean_name) > 80:
        raise AuthError("Name must be between 2 and 80 characters.", status_code=400)
    if not EMAIL_RE.match(clean_email):
        raise AuthError("Please enter a valid email address.", status_code=400)
    if len(password) < 6 or len(password) > 128:
        raise AuthError("Password must be between 6 and 128 characters.", status_code=400)

    pw_hash = _hash_password(password)
    created_at = datetime.now(timezone.utc).isoformat()

    with _get_conn() as conn:
        existing = conn.execute("SELECT id FROM users WHERE email = ?", (clean_email,)).fetchone()
        if existing:
            raise AuthError("An account with this email already exists.", status_code=409)
        cur = conn.execute(
            "INSERT INTO users (name, email, password_hash, created_at) VALUES (?, ?, ?, ?)",
            (clean_name, clean_email, pw_hash, created_at),
        )
        user_id = cur.lastrowid

    token = create_access_token(user_id=user_id, email=clean_email, name=clean_name)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user_id,
            "name": clean_name,
            "email": clean_email,
            "created_at": created_at,
        },
    }


def login_user(email: str, password: str) -> dict:
    clean_email = email.strip().lower()
    if not EMAIL_RE.match(clean_email) or not password:
        raise AuthError("Invalid email or password.", status_code=401)

    with _get_conn() as conn:
        row = conn.execute(
            "SELECT id, name, email, password_hash, created_at FROM users WHERE email = ?",
            (clean_email,),
        ).fetchone()

    if not row or not _verify_password(password, row["password_hash"]):
        raise AuthError("Invalid email or password.", status_code=401)

    token = create_access_token(user_id=row["id"], email=row["email"], name=row["name"])
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": row["id"],
            "name": row["name"],
            "email": row["email"],
            "created_at": row["created_at"],
        },
    }


def get_user_from_token(token: str) -> dict:
    payload = decode_access_token(token)
    user_id = int(payload["sub"])
    with _get_conn() as conn:
        row = conn.execute(
            "SELECT id, name, email, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
    if not row:
        raise AuthError("User account not found.", status_code=401)
    return {
        "id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "created_at": row["created_at"],
    }
