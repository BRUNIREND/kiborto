# -*- coding: utf-8 -*-
"""Профили печати: под какой принтер и слайсер собирать 3MF.

«Универсальный» профиль — только геометрия, такой 3MF открывает любой слайсер.
Остальные профили — настройки принтера, материалов и печати из проекта 3MF, сохранённого
в OrcaSlicer или Bambu Studio. Встроенные лежат в app/config/print_profiles, добавленные
пользователем — в папке данных. Новый принтер = новый файл проекта, код не меняется.
"""
from __future__ import annotations

import json
import re
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from app.paths import resource, user_data_dir

UNIVERSAL = "universal"
SETTINGS_FILE = "Metadata/project_settings.config"


class ProfileError(ValueError):
    """Текст ошибки показываем пользователю."""


@dataclass(frozen=True)
class PrintProfile:
    id: str
    title: str
    settings: Dict[str, Any] = field(default_factory=dict)      # пусто — универсальный
    application: str = ""
    orca_version: str = ""
    user: bool = False

    @property
    def universal(self) -> bool:
        return not self.settings

    def bed(self) -> Optional[Tuple[float, float, float, float]]:
        """Стол: (x0, y0, ширина, глубина) в мм."""
        pts = []
        for p in self.settings.get("printable_area") or []:
            m = re.fullmatch(r"\s*(-?[\d.]+)x(-?[\d.]+)\s*", str(p))
            if m:
                pts.append((float(m[1]), float(m[2])))
        if len(pts) < 3:
            return None
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)

    def height(self) -> Optional[float]:
        try:
            return float(self.settings["printable_height"])
        except (KeyError, TypeError, ValueError):
            return None

    def filaments(self) -> List[str]:
        return [str(x) for x in self.settings.get("filament_type") or []]

    def extruder(self, material: str) -> Optional[int]:
        """Номер материала в профиле (с единицы) или None, если такого нет."""
        for i, name in enumerate(self.filaments(), 1):
            if name.upper().startswith(material.upper()):
                return i
        return None

    def describe(self) -> str:
        if self.universal:
            return ("Только модели, без настроек печати. В слайсере выберите принтер и материалы, включите поддержки "
                    "и обход стенок при перемещениях (Avoid crossing walls) — меньше волос.")
        bed, h = self.bed(), self.height()
        parts = [f"Материалы: {', '.join(self.filaments()) or 'не заданы'}"]
        if bed and h:
            parts.append(f"область печати {bed[2]:.0f} × {bed[3]:.0f} × {h:.0f} мм")
        return "; ".join(parts) + ". Открывать в OrcaSlicer или Bambu Studio."


UNIVERSAL_PROFILE = PrintProfile(UNIVERSAL, "Любой слайсер (без настроек печати)")


def _user_dir() -> Path:
    path = user_data_dir() / "print_profiles"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _read(path: Path, user: bool) -> Optional[PrintProfile]:
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
        return PrintProfile(("user:" if user else "") + path.stem, d["title"], d["settings"],
                            d.get("application", ""), d.get("orca_version", ""), user)
    except (OSError, ValueError, KeyError, TypeError):
        return None                       # испорченный файл не должен мешать выгрузке


def load_all() -> List[PrintProfile]:
    found = [_read(p, False) for p in sorted(resource("app", "config", "print_profiles").glob("*.json"))]
    found += [_read(p, True) for p in sorted(_user_dir().glob("*.json"))]
    return [UNIVERSAL_PROFILE] + [p for p in found if p]


def import_project(path: Path | str) -> PrintProfile:
    """Добавляет профиль из проекта 3MF (OrcaSlicer / Bambu Studio)."""
    try:
        with zipfile.ZipFile(path) as z:
            names = set(z.namelist())
            if SETTINGS_FILE not in names:
                raise ProfileError("В этом файле нет настроек печати. Откройте OrcaSlicer или Bambu Studio, "
                                   "выберите принтер и материалы и сохраните проект: Файл → Сохранить проект как.")
            settings = json.loads(z.read(SETTINGS_FILE).decode("utf-8"))
            model = z.open("3D/3dmodel.model").read(8192).decode("utf-8", "replace") if "3D/3dmodel.model" in names else ""
    except (OSError, zipfile.BadZipFile) as exc:
        raise ProfileError("Не удалось прочитать файл — это не 3MF.") from exc
    except ValueError as exc:
        if isinstance(exc, ProfileError):
            raise
        raise ProfileError("Настройки печати в файле повреждены.") from exc

    def meta(name):
        m = re.search(rf'<metadata name="{name}">([^<]*)</metadata>', model)
        return m[1] if m else ""

    app, orca = meta("Application"), meta("OrcaSlicer")
    probe = PrintProfile("", "", settings)
    if probe.bed() is None or probe.height() is None:
        raise ProfileError("В проекте не указан размер стола принтера.")
    printer = str(settings.get("printer_settings_id") or settings.get("printer_model") or "Принтер")
    slicer = "OrcaSlicer" if orca or "orca" in app.lower() else "Bambu Studio"
    stem = re.sub(r"[^\w-]+", "_", printer).strip("_").lower() or "printer"
    target = _user_dir() / f"{stem}.json"
    data = {"title": f"{printer} ({slicer})", "source": Path(path).name,
            "application": app, "orca_version": orca, "settings": settings}
    target.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return _read(target, True)
