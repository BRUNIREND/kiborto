# -*- coding: utf-8 -*-
"""Пробник модели: время расчёта, число треугольников и габарит оболочки в мм.

    python -m app.devtools.probe_quality            # найдёт Blender 5.x и запустит себя внутри него

Пишет таблицу в logs/probe.txt: вариант → время, треугольники, габарит, проверка крепления.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def run_inside_blender(out_path: str) -> None:
    import bpy
    import numpy as np

    sys.path.insert(0, ROOT)
    from app.core.fit import describe
    from app.core.params import ParamCatalog
    from app.engine.worker import BlenderShell

    cfg_path = os.path.join(ROOT, "app", "config", "params.json")
    cfg = json.load(open(cfg_path, encoding="utf-8"))["engine"]
    cat = ParamCatalog.load(cfg_path)
    shell = BlenderShell(bpy, np, os.path.join(ROOT, cfg["blend_file"]), cfg)   # как в воркере
    lines = [f"Blender {bpy.app.version_string}",
             "Детали крепления: " + ", ".join(o.name for o in shell.parts)]

    def measure(label, values, quality="final"):
        label = f"[{quality}] {label}"
        t0 = time.perf_counter()
        try:
            verts, tris, warnings = shell.build(cat.engine_inputs(values), quality)
        except Exception as exc:
            lines.append(f"ОШИБКА  {label}: {exc}")
            return
        ms = (time.perf_counter() - t0) * 1000
        n = shell.last_meta["parts"]["shell_tris"]
        used = np.unique(tris[:n])
        pts = verts[used]
        size = (pts.max(axis=0) - pts.min(axis=0)) / cat.engine.unit_scale
        fit = shell.last_meta.get("fit") or {}
        lines.append(f"{ms:8.0f} мс  {n:8d} треуг. оболочки  габарит {' × '.join(f'{d:.0f}' for d in size)} мм  {label}")
        lines.append(f"          время: {shell.last_meta.get('timing_ms')}")
        lines.append("          крепление: " + (describe(fit) or f"помещается (высота {fit.get('mount_z_mm')} мм)"))
        for w in warnings:
            lines.append(f"          ! {w}")

    base = cat.defaults()
    measure("значения по умолчанию", base)
    measure("повтор", base)
    measure("превью: обхват 3 = 500 (крепление из кэша)", dict(base, girth_3=500), "preview")
    measure("превью: обхват 1 = 260", dict(base, girth_1=260), "preview")
    measure("превью: Ø штанги 35 (крепление пересчитывается)", dict(base, shaft_diameter=35), "preview")
    measure("худая нога: обхваты 200/280/360/320", dict(base, girth_1=200, girth_2=280, girth_3=360, girth_4=320))
    measure("очень худая щиколотка: 160/230", dict(base, girth_1=160, girth_2=230))
    measure("крепление выше: 150 мм", dict(base, mount_height=150))
    measure("крупная нога: 320/420/560/480", dict(base, girth_1=320, girth_2=420, girth_3=560, girth_4=480))
    measure("штанга 150, штанга Ø30", dict(base, shaft_length=150, shaft_diameter=30))
    measure("вырез 0 мм", dict(base, cutout_depth=0))
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main() -> int:
    os.makedirs(os.path.join(ROOT, "logs"), exist_ok=True)
    out = os.path.join(ROOT, "logs", "probe.txt")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    try:
        import bpy  # noqa: F401
        run_inside_blender(out)
        return 0
    except ImportError:
        pass
    sys.path.insert(0, ROOT)
    from app.engine.locate import find_installed_blender
    blender = os.environ.get("KIBORTO_BLENDER") or find_installed_blender()
    if not blender:
        print("Blender 5.x не найден")
        return 1
    return subprocess.call([blender, "-b", "--factory-startup", "--python", os.path.abspath(__file__), "--"])


if __name__ == "__main__":
    if "--" in sys.argv:          # запущены внутри Blender
        run_inside_blender(os.path.join(ROOT, "logs", "probe.txt"))
    else:
        sys.exit(main())
