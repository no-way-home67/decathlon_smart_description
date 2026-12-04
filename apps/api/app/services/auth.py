"""Accounts: password hashing (scrypt, stdlib) and opaque bearer sessions.

Secrets never go into ``users.json``: password hashes are in ``credentials.json`` and only the
SHA-256 of each session token is stored in ``sessions.json`` (both git-ignored).
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

from app.models.auth import AuthResponse, LoginRequest, RegisterRequest
from app.models.user import UserCreate, UserProfile
from app.repositories.json_store import JsonFileStore
from app.services.users import create_user, get_user

SESSION_TTL = timedelta(days=7)
_N, _R, _P = 2**14, 8, 1


class AuthenticationError(Exception):
    """Wrong credentials or invalid/expired session (always the same generic message)."""


def hash_password(password: str, *, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=_N, r=_R, p=_P, dklen=32)
    b64 = lambda b: base64.b64encode(b).decode("ascii")  # noqa: E731
    return f"scrypt${_N}${_R}${_P}${b64(salt)}${b64(digest)}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        scheme, n, r, p, salt_b64, digest_b64 = encoded.split("$")
        if scheme != "scrypt":
            return False
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(digest_b64)
        actual = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=int(n), r=int(r), p=int(p), dklen=len(expected))
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(actual, expected)


# used to spend the same time when the e-mail is unknown (no account enumeration by timing)
_DUMMY_HASH = hash_password("not-a-real-password", salt=b"\x00" * 16)


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _new_session(store: JsonFileStore, user_id: str) -> tuple[str, int]:
    token = secrets.token_urlsafe(32)
    now = datetime.now(UTC)

    def add(sessions: list[dict[str, Any]]) -> None:
        # drop expired sessions while we are here
        sessions[:] = [s for s in sessions if str(s.get("expires_at", "")) > now.isoformat()]
        sessions.append(
            {
                "token_sha256": _token_hash(token),
                "user_id": user_id,
                "created_at": now.isoformat(),
                "expires_at": (now + SESSION_TTL).isoformat(),
            }
        )

    store.mutate("sessions", add)
    return token, int(SESSION_TTL.total_seconds())


def register(store: JsonFileStore, payload: RegisterRequest) -> AuthResponse:
    profile = create_user(store, UserCreate(**payload.model_dump(exclude={"password"})))
    encoded = hash_password(payload.password)

    def add(credentials: list[dict[str, Any]]) -> None:
        credentials.append({"user_id": profile.id, "password_hash": encoded})

    store.mutate("credentials", add)
    token, ttl = _new_session(store, profile.id)
    return AuthResponse(token=token, expires_in=ttl, user=profile)


def login(store: JsonFileStore, payload: LoginRequest) -> AuthResponse:
    email = str(payload.email).lower()
    user = next((u for u in store.read("users") if str(u.get("email", "")).casefold() == email), None)
    cred = None
    if user is not None:
        cred = next((c for c in store.read("credentials") if c.get("user_id") == user.get("id")), None)
    if user is None or cred is None:
        verify_password(payload.password, _DUMMY_HASH)
        raise AuthenticationError("Invalid email or password.")
    if not verify_password(payload.password, str(cred.get("password_hash", ""))):
        raise AuthenticationError("Invalid email or password.")
    token, ttl = _new_session(store, user["id"])
    return AuthResponse(token=token, expires_in=ttl, user=get_user(store, user["id"]))


def user_for_token(store: JsonFileStore, token: str | None) -> UserProfile:
    if not token:
        raise AuthenticationError("Not authenticated.")
    digest = _token_hash(token)
    now = datetime.now(UTC).isoformat()
    session = next(
        (s for s in store.read("sessions") if hmac.compare_digest(str(s.get("token_sha256", "")), digest)),
        None,
    )
    if session is None or str(session.get("expires_at", "")) <= now:
        raise AuthenticationError("Not authenticated.")
    return get_user(store, session["user_id"])


def logout(store: JsonFileStore, token: str | None) -> None:
    if not token:
        return
    digest = _token_hash(token)

    def remove(sessions: list[dict[str, Any]]) -> None:
        sessions[:] = [s for s in sessions if s.get("token_sha256") != digest]

    store.mutate("sessions", remove)
