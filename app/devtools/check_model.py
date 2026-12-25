# -*- coding: utf-8 -*-
"""Проверка assets/shell.blend настоящим Blender (bpy): python -m app.devtools.check_model

Открывает модель, строит черновик и точную форму при значениях по умолчанию и проверяет,
что все входы и детали на месте, а сетки для печати замкнуты. Запускается в каждой сборке на GitHub.
"""
from __future__ import annotations

import json
import sys
import time


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    import bpy
    import numpy as np
    from app.core.params import ParamCatalog
    from app.engine.worker import BlenderShell
    from app.export.threemf import build_objects, mesh_problems
    from app.paths import resource

    cfg = json.loads(resource("app", "config", "params.json").read_text(encoding="utf-8"))["engine"]
    cat = ParamCatalog.load()
    shell = BlenderShell(bpy, np, str(resource(*cfg["blend_file"].split("/"))), cfg)
    problems = []
    for quality in ("preview", "final"):
        started = time.perf_counter()
        v, t, warnings = shell.build(cat.engine_inputs(cat.defaults()), quality)
        print(f"{quality}: {time.perf_counter() - started:.2f} с, {len(t)} треугольников")
        problems += warnings
    objects = build_objects(v, t, shell.last_meta, cfg["print"], 1000.0, True)
    for o in objects:
        print(f"  {o.name} ({o.material}): {' × '.join(f'{x:.1f}' for x in o.size)} мм")
    problems += mesh_problems(objects)
    fit = shell.last_meta.get("fit") or {}
    print("Крепление:", fit)
    print("\n".join(f"ОШИБКА: {p}" for p in problems) or f"Модель в порядке, Blender {bpy.app.version_string}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
