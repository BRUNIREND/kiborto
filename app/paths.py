# -*- coding: utf-8 -*-
"""Пути к ресурсам приложения и к пользовательским данным.

Работает и из исходников, и из сборки PyInstaller (sys.frozen / sys._MEIPASS).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NAME = "Kiborto Shell"
APP_ORG = "Kiborto"


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def resource_root() -> Path:
    """Корень, относительно которого лежат app/ и assets/."""
    if is_frozen():
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parent.parent


def resource(*parts: str) -> Path:
    return resource_root().joinpath(*parts)


def user_data_dir() -> Path:
    """Папка для базы проектов, логов и настроек пользователя."""
    override = os.environ.get("KIBORTO_DATA_DIR")
    if override:
        path = Path(override)
    elif sys.platform == "win32":
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        path = Path(base) / APP_ORG / "Shell"
    elif sys.platform == "darwin":
        path = Path.home() / "Library" / "Application Support" / APP_NAME
    else:
        base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
        path = Path(base) / "kiborto-shell"
    path.mkdir(parents=True, exist_ok=True)
    return path


def logs_dir() -> Path:
    path = user_data_dir() / "logs"
    path.mkdir(parents=True, exist_ok=True)
    return path


def database_path() -> Path:
    return user_data_dir() / "projects.db"


def settings_path() -> Path:
    return user_data_dir() / "settings.json"
