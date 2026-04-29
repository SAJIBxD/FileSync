from __future__ import annotations

import hashlib
import os
from datetime import UTC, datetime, timedelta
from typing import Final

import bcrypt
import jwt
from jwt import InvalidTokenError

SECRET_KEY: Final[str] = os.getenv("SECRET_KEY", "change-this-secret-key-for-local-dev")
ALGORITHM: Final[str] = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES: Final[int] = 60


def _sha256_prehash(password: str) -> bytes:
    """Pre-hash to keep bcrypt input below its 72-byte truncation limit."""
    digest = hashlib.sha256(password.encode("utf-8")).hexdigest()
    return digest.encode("utf-8")


def hash_password(password: str) -> str:
    prehashed = _sha256_prehash(password)
    return bcrypt.hashpw(prehashed, bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    prehashed = _sha256_prehash(password)
    return bcrypt.checkpw(prehashed, password_hash.encode("utf-8"))


def create_access_token(username: str) -> str:
    expires_at = datetime.now(UTC) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        "sub": username,
        "exp": expires_at,
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> str | None:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if not isinstance(username, str):
            return None
        return username
    except InvalidTokenError:
        return None
