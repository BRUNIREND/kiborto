# -*- coding: utf-8 -*-
"""Выбор способа запуска геометрического воркера.

Порядок:
  1. KIBORTO_ENGINE=demo           — демо-движок без Blender (разработка UI);
  2. KIBORTO_BLENDER=<путь>        — явно указанный blender.exe (разработчик);
  3. настройка blender_path        — путь из окна «Настройки»;
  4. модуль bpy в текущем Python   — штатный режим сборки, Blender скрыт внутри;
  5. установленный Blender 5.x     — поиск в стандартных папках.
"""
from __future__ import annotations

import glob
import importlib.util
import os
import re
import shutil
import sys
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from app.paths import is_frozen, resource, resource_root

MIN_BLENDER = (5, 0)


@dataclass
class EngineLaunch:
    kind: str                 # "demo" | "bpy" | "blender"
    command: List[str]
    description: str
    env: Dict[str, str] = field(default_factory=dict)
    cwd: Optional[str] = None


class EngineNotFound(RuntimeError):
    pass


def _config_path() -> str:
    return str(resource("app", "config", "params.json"))


def _python_worker(module: str, kind: str, description: str) -> EngineLaunch:
    root = str(resource_root())
    if is_frozen():
        flag = "--demo-worker" if kind == "demo" else "--geometry-worker"
        cmd = [engine_executable(), flag, "--config", _config_path(), "--root", root]
    else:
        cmd = [sys.executable, "-u", "-m", module, "--config", _config_path(), "--root", root]
    env = {"PYTHONPATH": root + os.pathsep + os.environ.get("PYTHONPATH", ""), "PYTHONUTF8": "1"}
    return EngineLaunch(kind, cmd, description, env=env, cwd=root)


def engine_executable() -> str:
    """В сборке воркер — отдельный консольный exe рядом с приложением (KibortoEngine):
    у оконного exe на Windows нет нормальных stdin/stdout для протокола."""
    name = "KibortoEngine.exe" if sys.platform == "win32" else "KibortoEngine"
    sibling = os.path.join(os.path.dirname(sys.executable), name)
    return sibling if os.path.exists(sibling) else sys.executable


def blender_command(blender: str) -> EngineLaunch:
    root = str(resource_root())
    worker = str(resource("app", "engine", "worker.py"))
    cmd = [blender, "-b", "--factory-startup", "--python-exit-code", "1",
           "--python", worker, "--", "--config", _config_path(), "--root", root]
    return EngineLaunch("blender", cmd, f"Blender: {blender}", env={"PYTHONUTF8": "1"}, cwd=root)


def _version_of(path: str) -> tuple:
    m = re.search(r"(\d+)\.(\d+)", path)
    return (int(m.group(1)), int(m.group(2))) if m else (0, 0)


def find_installed_blender() -> Optional[str]:
    candidates: List[str] = []
    if sys.platform == "win32":
        for base in filter(None, {os.environ.get("ProgramFiles"), os.environ.get("ProgramW6432"),
                                  r"C:\Program Files"}):
            candidates += glob.glob(os.path.join(base, "Blender Foundation", "Blender *", "blender.exe"))
        steam = r"C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe"
        if os.path.exists(steam):
            candidates.append(steam)
    elif sys.platform == "darwin":
        candidates += glob.glob("/Applications/Blender*.app/Contents/MacOS/Blender")
    found = shutil.which("blender")
    if found:
        candidates.append(found)
    good = [c for c in candidates if _version_of(c) >= MIN_BLENDER or _version_of(c) == (0, 0)]
    good.sort(key=_version_of, reverse=True)
    return good[0] if good else None


def locate(settings: Optional[dict] = None) -> EngineLaunch:
    settings = settings or {}
    mode = os.environ.get("KIBORTO_ENGINE", "").strip().lower()
    if mode == "demo" or settings.get("engine") == "demo":
        return _python_worker("app.engine.fake_worker", "demo", "Демо-движок (без Blender)")

    explicit = os.environ.get("KIBORTO_BLENDER") or settings.get("blender_path")
    if explicit:
        if not os.path.exists(explicit):
            raise EngineNotFound(f"Указанный Blender не найден: {explicit}")
        return blender_command(explicit)

    if importlib.util.find_spec("bpy") is not None:
        return _python_worker("app.engine.worker", "bpy", "Встроенный модуль Blender (bpy)")

    installed = find_installed_blender()
    if installed:
        return blender_command(installed)

    raise EngineNotFound(
        "Модуль расчёта формы не найден. Нужен встроенный модуль bpy 5.x "
        "или установленный Blender 5.x.")
