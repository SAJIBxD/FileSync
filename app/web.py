from __future__ import annotations

from pathlib import Path

TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "templates"


def _read_template(name: str) -> str:
    return (TEMPLATE_DIR / name).read_text(encoding="utf-8")


def render_homepage() -> str:
    return _read_template("home.html")


def render_create_user_page() -> str:
    return _read_template("create_user.html")


def render_user_page(username: str) -> str:
    template = _read_template("user.html")
    return template.replace("{{USERNAME}}", username)
