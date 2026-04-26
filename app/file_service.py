from __future__ import annotations

import os
import re
from pathlib import Path

from fastapi import UploadFile

UPLOAD_ROOT = Path("uploads")
SAFE_FILENAME_PATTERN = re.compile(r"[^A-Za-z0-9._-]")
MAX_TOTAL_USER_BYTES = 100 * 1024 * 1024


def ensure_user_directory(username: str) -> Path:
    user_dir = UPLOAD_ROOT / username
    user_dir.mkdir(parents=True, exist_ok=True)
    return user_dir


def sanitize_filename(filename: str) -> str:
    # Drop path components first to stop path traversal attempts.
    name_only = os.path.basename(filename)
    sanitized = SAFE_FILENAME_PATTERN.sub("_", name_only).strip("._")
    if not sanitized:
        return "file"
    return sanitized


def _build_unique_filename(user_dir: Path, original_filename: str) -> str:
    safe_original = sanitize_filename(original_filename)
    if not (user_dir / safe_original).exists():
        return safe_original

    stem = Path(safe_original).stem or "file"
    suffix = Path(safe_original).suffix
    counter = 1
    while True:
        candidate = f"{stem}_{counter}{suffix}"
        if not (user_dir / candidate).exists():
            return candidate
        counter += 1


def _get_directory_size_bytes(directory: Path) -> int:
    total = 0
    for item in directory.iterdir():
        if item.is_file():
            total += item.stat().st_size
    return total


def _get_upload_size_bytes(upload_file: UploadFile) -> int:
    upload_file.file.seek(0, os.SEEK_END)
    size = upload_file.file.tell()
    upload_file.file.seek(0)
    return size


def _resolve_user_file_path(username: str, filename: str) -> Path:
    user_dir = ensure_user_directory(username).resolve()
    safe_name = sanitize_filename(filename)
    candidate = (user_dir / safe_name).resolve()

    if os.path.commonpath([str(user_dir), str(candidate)]) != str(user_dir):
        raise ValueError("Invalid file path")

    return candidate


async def save_upload(username: str, upload_file: UploadFile) -> str:
    user_dir = ensure_user_directory(username)
    upload_size = _get_upload_size_bytes(upload_file)
    current_total = _get_directory_size_bytes(user_dir)
    if current_total + upload_size > MAX_TOTAL_USER_BYTES:
        await upload_file.close()
        raise ValueError("Total file size limit exceeded (100 MB)")

    storage_name = _build_unique_filename(user_dir, upload_file.filename or "file")
    destination = user_dir / storage_name

    with destination.open("wb") as output:
        while True:
            chunk = await upload_file.read(1024 * 1024)
            if not chunk:
                break
            output.write(chunk)

    await upload_file.close()
    return storage_name


def list_files(username: str) -> list[str]:
    user_dir = ensure_user_directory(username)
    return sorted(
        [item.name for item in user_dir.iterdir() if item.is_file()]
    )


def delete_file(username: str, filename: str) -> bool:
    target = _resolve_user_file_path(username, filename)
    if not target.exists() or not target.is_file():
        return False

    target.unlink()
    return True


def get_file_path(username: str, filename: str) -> Path | None:
    target = _resolve_user_file_path(username, filename)
    if not target.exists() or not target.is_file():
        return None

    return target
