# -*- coding: utf-8 -*-
"""Настройки пользователя (JSON в папке данных)."""
from __future__ import annotations

import json
import logging
from typing import Any, Dict

from app.paths import settings_path

log = logging.getLogger("settings")

DEFAULTS: Dict[str, Any] = {
    "blender_path": "",      # пусто — встроенный bpy или найденный Blender 5.x
    "slicer_path": "",       # PrusaSlicer / OrcaSlicer CLI
    "slicer_profile": "",    # .ini профиль печати
}


def load() -> Dict[str, Any]:
    data = dict(DEFAULTS)
    path = settings_path()
    if path.exists():
        try:
            data.update(json.loads(path.read_text(encoding="utf-8")))
        except Exception:
            log.exception("Не удалось прочитать настройки, используются значения по умолчанию")
    return data


def save(data: Dict[str, Any]) -> None:
    settings_path().write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
