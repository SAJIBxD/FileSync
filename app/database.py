from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any

DB_PATH = Path("db.json")
_DB_LOCK = threading.RLock()


def _ensure_db_exists() -> None:
    if DB_PATH.exists():
        return

    DB_PATH.write_text(json.dumps({"users": []}, indent=2), encoding="utf-8")


def _read_db() -> dict[str, Any]:
    _ensure_db_exists()
    with _DB_LOCK:
        data = json.loads(DB_PATH.read_text(encoding="utf-8"))

    if "users" not in data or not isinstance(data["users"], list):
        data = {"users": []}

    return data


def _write_db(data: dict[str, Any]) -> None:
    with _DB_LOCK:
        DB_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")


def get_user(username: str) -> dict[str, str] | None:
    data = _read_db()
    for user in data["users"]:
        if user.get("username") == username:
            return {
                "username": str(user["username"]),
                "password_hash": str(user["password_hash"]),
                "api_token": str(user["api_token"]),
            }
    return None


def get_user_by_api_token(api_token: str) -> dict[str, str] | None:
    data = _read_db()
    for user in data["users"]:
        if user.get("api_token") == api_token:
            return {
                "username": str(user["username"]),
                "password_hash": str(user["password_hash"]),
                "api_token": str(user["api_token"]),
            }
    return None


def create_user(username: str, password_hash: str, api_token: str) -> dict[str, str]:
    data = _read_db()

    if any(user.get("username") == username for user in data["users"]):
        raise ValueError("User already exists")

    user = {
        "username": username,
        "password_hash": password_hash,
        "api_token": api_token,
    }
    data["users"].append(user)
    _write_db(data)

    return user


def update_user_api_token(username: str, api_token: str) -> dict[str, str] | None:
    data = _read_db()
    for user in data["users"]:
        if user.get("username") == username:
            user["api_token"] = api_token
            _write_db(data)
            return {
                "username": str(user["username"]),
                "password_hash": str(user["password_hash"]),
                "api_token": str(user["api_token"]),
            }
    return None
