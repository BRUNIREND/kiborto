# -*- coding: utf-8 -*-
"""Пробник качества: какие упрощения модели дают быстрое и непустое превью.

    python -m app.devtools.probe_quality            # найдёт Blender 5.x и запустит себя внутри него

Пишет таблицу в docs/screens/probe.txt: вариант → время, число треугольников.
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
    sub = nodes.get("Subdivision Surface")
    grid = nodes.get("Grid")
    lines.append(f"GN Subdivision Level = {sub.inputs['Level'].default_value if sub else 'нет узла'}; "
                 f"Grid Vertices X = {grid.inputs['Vertices X'].default_value if grid else 'нет узла'}")

    # значения по умолчанию из params.json (как в приложении)
    sys.path.insert(0, ROOT)
    from app.core.params import ParamCatalog
    cat = ParamCatalog.load(os.path.join(ROOT, "app", "config", "params.json"))
    from app.engine.worker import get_modifier_input, set_modifier_input
    for k, v in cat.engine_inputs(cat.defaults()).items():
        before = get_modifier_input(mod, k)
        ok = set_modifier_input(mod, k, v)
        lines.append(f"вход {k}: {before} → {get_modifier_input(mod, k)} {'' if ok else '(НЕ ЗАПИСАН)'}")
    boolean = next((m for m in obj.modifiers if m.type == "BOOLEAN"), None)
    base_solver = boolean.solver if boolean else None

    base_vis = {m.name: m.show_viewport for m in obj.modifiers}
    base_level = sub.inputs["Level"].default_value if sub else None
    base_grid = grid.inputs["Vertices X"].default_value if grid else None

    def measure(label, off=(), level=None, grid_x=None, only_until=None, solver=None):
        names = [m.name for m in obj.modifiers]
        if boolean is not None:
            try:
                boolean.solver = solver or base_solver
            except Exception as exc:
                lines.append(f"solver {solver}: {exc}")
                return
        for m in obj.modifiers:
            m.show_viewport = base_vis[m.name] and m.name not in off
            if only_until is not None and names.index(m.name) > names.index(only_until):
                m.show_viewport = False
        if sub:
            sub.inputs["Level"].default_value = base_level if level is None else level
        if grid:
            grid.inputs["Vertices X"].default_value = base_grid if grid_x is None else grid_x
        obj.update_tag()
        t0 = time.perf_counter()
        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()
        ev = obj.evaluated_get(dg)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        n = len(me.loop_triangles)
        ev.to_mesh_clear()
        lines.append(f"{(time.perf_counter() - t0) * 1000:8.0f} мс  {n:8d} треуг.  {label}")

    mods = [m.name for m in obj.modifiers]
    measure("полное качество")
    for name in mods:
        measure(f"стек до «{name}» включительно", only_until=name)
    for lvl in (0, 1, 2):
        measure(f"GN Subdivision = {lvl}", level=lvl)
    for solver in ("MANIFOLD", "FLOAT"):
        for lvl in (3, 2, 1):
            measure(f"Boolean solver = {solver}, GN Subdivision = {lvl}", level=lvl, solver=solver)
    lines.append(f"(исходный solver: {base_solver})")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main() -> int:
    out = os.path.join(ROOT, "docs", "screens", "probe.txt")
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
        run_inside_blender(os.path.join(ROOT, "docs", "screens", "probe.txt"))
    else:
        sys.exit(main())
