# -*- coding: utf-8 -*-
"""Запуск слайсера из командной строки.

Принтер ещё не выбран, поэтому поддержан общий вариант для PrusaSlicer /
OrcaSlicer: `slicer --export-gcode --load profile.ini -o out.gcode model.stl`.
Раскладку оболочки и креплений по столам добавим, когда определимся с принтером.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import List


class SlicerError(RuntimeError):
    pass


def is_configured(settings: dict) -> bool:
    path = settings.get("slicer_path") or ""
    profile = settings.get("slicer_profile") or ""
    return bool(path and os.path.exists(path) and profile and os.path.exists(profile))


def slice_to_gcode(settings: dict, models: List[Path], out_path: Path, timeout: int = 600) -> Path:
    exe, profile = settings["slicer_path"], settings["slicer_profile"]
    cmd = [exe, "--export-gcode", "--load", profile, "-o", str(out_path)] + [str(m) for m in models]
    flags = 0x08000000 if sys.platform == "win32" else 0
    try:
        proc = subprocess.run(cmd, capture_output=True, timeout=timeout, creationflags=flags)
    except subprocess.TimeoutExpired as exc:
        raise SlicerError("Слайсер не успел обработать модель") from exc
    except OSError as exc:
        raise SlicerError(f"Не удалось запустить слайсер: {exc}") from exc
    if proc.returncode != 0 or not out_path.exists():
        tail = (proc.stderr or proc.stdout or b"").decode("utf-8", "replace")[-800:]
        raise SlicerError(f"Слайсер завершился с ошибкой (код {proc.returncode}).\n{tail}")
    return out_path
