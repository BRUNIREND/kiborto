# -*- coding: utf-8 -*-
"""Пробник модели: время расчёта, число треугольников и габарит оболочки в мм.

    python -m app.devtools.probe_quality            # найдёт Blender 5.x и запустит себя внутри него

Пишет таблицу в logs/probe.txt: вариант → время, число треугольников.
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

    cfg = json.load(open(os.path.join(ROOT, "app", "config", "params.json"), encoding="utf-8"))["engine"]
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, cfg["blend_file"]), load_ui=False)
    obj = bpy.data.objects[cfg["object"]]
    mod = obj.modifiers[cfg["modifier"]]
    nodes = mod.node_group.nodes
    lines = [f"Blender {bpy.app.version_string}", "Модификаторы: " + ", ".join(
        f"{m.name} ({m.type}, viewport={m.show_viewport})" for m in obj.modifiers)]
    sys.path.insert(0, ROOT)
    from app.core.params import ParamCatalog
    from app.engine.worker import get_modifier_input, set_modifier_input
    cat = ParamCatalog.load(os.path.join(ROOT, "app", "config", "params.json"))
    lines.append("Объекты сцены: " + ", ".join(o.name for o in bpy.data.objects))

    def apply(values):
        for k, v in cat.engine_inputs(values).items():
            if not set_modifier_input(mod, k, v):
                lines.append(f"вход {k}: НЕ ЗАПИСАН")

    def measure(label, values):
        apply(values)
        obj.update_tag()
        t0 = time.perf_counter()
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        ev = obj.evaluated_get(dg)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        n = len(me.loop_triangles)
        mw = ev.matrix_world
        pts = [mw @ v.co for v in me.vertices]
        ev.to_mesh_clear()
        ms = (time.perf_counter() - t0) * 1000
        if pts:
            size = [(max(p[i] for p in pts) - min(p[i] for p in pts)) / cat.engine.unit_scale for i in range(3)]
            dims = " × ".join(f"{d:.0f}" for d in size)
        else:
            dims = "ПУСТО"
        lines.append(f"{ms:8.0f} мс  {n:8d} треуг.  габарит {dims} мм  {label}")

    base = cat.defaults()
    for k in cat.engine_inputs(base):
        lines.append(f"вход {k}: в файле {get_modifier_input(mod, k)}")
    measure("значения по умолчанию (как в файле моделлера)", base)
    measure("повтор — проверка кэша", base)
    lines.append("— остальные объекты скрыты (как в воркере) —")
    for o in bpy.data.objects:
        if o is not obj:
            o.hide_viewport = True
    measure("значения по умолчанию", base)
    measure("худая нога: обхваты 200/280/360/320", dict(base, girth_1=200, girth_2=280, girth_3=360, girth_4=320))
    measure("высокая нога 520, остаток 300", dict(base, leg_height=520, shell_height=300))
    measure("короткая нога 300, остаток 300", dict(base, leg_height=300, shell_height=300))
    measure("крупная нога: 320/420/560/480", dict(base, girth_1=320, girth_2=420, girth_3=560, girth_4=480))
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
