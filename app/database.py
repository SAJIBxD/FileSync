from __future__ import annotations

import os
import threading
from typing import Any

from pymongo import ASCENDING, MongoClient
from pymongo.collection import Collection
from pymongo.errors import DuplicateKeyError

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGODB_DB = os.getenv("MONGODB_DB", "filesync")
_DB_LOCK = threading.RLock()
_INDEXES_READY = False
_CLIENT = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=3000)
_USERS_COLLECTION: Collection[dict[str, Any]] = _CLIENT[MONGODB_DB]["users"]


def _ensure_indexes() -> None:
    global _INDEXES_READY
    if _INDEXES_READY:
        return

    with _DB_LOCK:
        if _INDEXES_READY:
            return

        _USERS_COLLECTION.create_index([("username", ASCENDING)], unique=True)
        _INDEXES_READY = True


def _normalize_user(document: dict[str, Any] | None) -> dict[str, str] | None:
    if document is None:
        return None

    return {
        "username": str(document["username"]),
        "password_hash": str(document["password_hash"]),
    }


def get_user(username: str) -> dict[str, str] | None:
    _ensure_indexes()
    document = _USERS_COLLECTION.find_one(
        {"username": username},
        {"_id": 0, "username": 1, "password_hash": 1},
    )
    return _normalize_user(document)


def create_user(username: str, password_hash: str) -> dict[str, str]:
    _ensure_indexes()
    user = {
        "username": username,
        "password_hash": password_hash,
    }

    try:
        _USERS_COLLECTION.insert_one(user)
    except DuplicateKeyError as exc:
        if get_user(username) is not None:
            raise ValueError("User already exists") from exc
        raise

    return user
