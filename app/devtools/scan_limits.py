# -*- coding: utf-8 -*-
"""Поиск безопасных границ параметров на настоящей модели.

    python -m app.devtools.scan_limits        # найдёт Blender 5.x и запустит себя внутри него

Меняет параметры по одному и связками, строит оболочку и смотрит, цела ли она:
сетка замкнута, нет самопересечений, сечения соответствуют заданным обхватам.
Пишет logs/scan_limits.txt (таблица) и logs/scan_limits.json; logs/scan_default.npz —
сетки при значениях по умолчанию (для проверки выгрузки 3MF).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LOGS = os.path.join(ROOT, "logs")


def edge_defects(np, tris):
    e = np.sort(np.vstack([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]]), axis=1).astype(np.int64)
    _, c = np.unique(e[:, 0] << 32 | e[:, 1], return_counts=True)
    return int((c == 1).sum()), int((c > 2).sum())


def self_hits(np, v, t):
    """Число пар пересекающихся треугольников без общих вершин."""
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons(v.tolist(), t.tolist(), all_triangles=True)
    pairs = np.array(tree.overlap(tree), dtype=np.int64).reshape(-1, 2)
    pairs = pairs[pairs[:, 0] < pairs[:, 1]]
    if not len(pairs):
        return 0
    a, b = t[pairs[:, 0]], t[pairs[:, 1]]
    shared = (a[:, :, None] == b[:, None, :]).any(axis=(1, 2))
    return int((~shared).sum())


def section_shape(np, v, t, girths, height):
    """Худшее по высоте отношение «вылет стенки от центра сечения / радиус круга того же обхвата»."""
    from app.engine.worker import LEVELS, section_points
    top = v[:, 2].max()
    worst = 0.0
    for z in np.linspace(0.02, 0.9, 12) * top:
        s = section_points(np, v, t, z)
        if len(s) < 10:
            continue
        c = (s[:, :2].max(axis=0) + s[:, :2].min(axis=0)) / 2
        r = np.hypot(*(s[:, :2] - c).T).max()
        worst = max(worst, r * 2 * np.pi / float(np.interp(z / height, LEVELS, girths)))
    return round(float(worst), 3)


def run_inside_blender() -> None:
    import bpy
    import numpy as np
    sys.path.insert(0, ROOT)
    from app.core.fit import describe
    from app.core.params import ParamCatalog
    from app.engine.worker import BlenderShell

    cfg_path = os.path.join(ROOT, "app", "config", "params.json")
    cfg = json.load(open(cfg_path, encoding="utf-8"))["engine"]
    cat = ParamCatalog.load(cfg_path)
    sh = BlenderShell(bpy, np, os.path.join(ROOT, cfg["blend_file"]), cfg)
    base = cat.defaults()
    txt = open(os.path.join(LOGS, "scan_limits.txt"), "w", encoding="utf-8")
    rows = []

    def say(line):
        txt.write(line + "\n")
        txt.flush()

    say(f"Blender {bpy.app.version_string}; деталей крепления: {len(sh.parts)}; нет в модели: {sh.missing_parts}")

    # 1. целиком, с креплением
    def full(label, vals, save=False):
        t0 = time.perf_counter()
        try:
            v, t, w = sh.build(cat.engine_inputs(vals), "final")
        except Exception as exc:
            say(f"[крепление] {label}: ОШИБКА {exc}")
            return
        parts = sh.last_meta["parts"]
        st = t[:parts["shell_tris"]]
        size = np.ptp(v[np.unique(st)], axis=0) * 1000
        say(f"[оболочка] {label}: {'×'.join(f'{x:.1f}' for x in size)} мм, {len(st)} тр., края {edge_defects(np, st)}")
        off, info = parts["shell_tris"], []
        for name, n in parts["items"]:
            tt = t[off:off + n]
            off += n
            size = np.ptp(v[np.unique(tt)], axis=0) * 1000
            info.append(f"{name}: {'×'.join(f'{x:.1f}' for x in size)} края {edge_defects(np, tt)}")
        fit = sh.last_meta.get("fit") or {}
        rows.append({"group": "mount", "label": label, "values": vals, "fit": fit, "parts": info, "warnings": w})
        say(f"[крепление] {label}: {time.perf_counter() - t0:.1f} с; {describe(fit) or 'помещается'}; {w}")
        for i in info:
            say("      " + i)
        if save:
            np.savez_compressed(os.path.join(LOGS, "scan_default.npz"), v=v, t=t, meta=json.dumps(sh.last_meta))

    if os.environ.get("KIBORTO_SCAN") == "shaft":      # быстро: крепление на разных штангах (~1 мин)
        from app.engine.worker import get_modifier_input
        ax = np.array(cfg["fit_check"]["shaft_axis_mm"]) / 1000
        for quality in ("final", "preview", "preview"):
            t0 = time.perf_counter()
            _, t, w = sh.build(cat.engine_inputs(dict(base, girth_1=base["girth_1"] + len(rows))), quality)
            rows.append({"group": "time", "label": quality})
            say(f"[время] {quality}: {time.perf_counter() - t0:.2f} с, {len(t)} тр.; {w}")
        for o in bpy.data.objects:
            if o.name.startswith(("Магнит •", "Резак")):
                say(f"      {o.name}: {[round(x * 1000, 2) for x in o.dimensions]} мм")
        for d in (33, 34, 35):
            full(f"Ø штанги {d}", dict(base, shaft_diameter=d))
            got = get_modifier_input(sh.extra["mount"], "Socket_13")
            r = {n: round(float(np.hypot(*(c[:, :2] - ax).T).min()) * 2000, 2) for n, c, _ in sh._parts_cache
                 if n.startswith(("GN", "Pad"))}
            say(f"      вход модели {got}; внутренний Ø деталей, мм: {r}")
        say("ГОТОВО")
        txt.close()
        return

    corners = os.environ.get("KIBORTO_SCAN") == "corners"
    lo = {p.id: p.min for p in cat.params}
    hi = {p.id: p.max for p in cat.params}
    girth = lambda *g: {f"girth_{i + 1}": x for i, x in enumerate(g)}
    a, b = lo["girth_1"], hi["girth_1"]
    CORNERS = {
        "все обхваты минимум": girth(a, a, a, a), "все обхваты максимум": girth(b, b, b, b),
        "узко-широко": girth(a, b, a, b), "широко-узко": girth(b, a, b, a),
        "минимумы, длинная": dict(girth(a, a, a, a), shaft_length=250),
        "короткая голень": dict(leg_height=lo["leg_height"]),
        "короткая голень, максимум обхватов": dict(girth(b, b, b, b), leg_height=lo["leg_height"]),
        "всё по минимуму": lo, "всё по максимуму": hi,
        "вырез максимальный": dict(cutout_depth=hi["cutout_depth"], cutout_angle=hi["cutout_angle"]),
        "штанга 150 (была дырка)": dict(shaft_length=150), "вырез 180 (была дырка)": dict(cutout_depth=180),
    }
    if corners:
        for name in ("все обхваты минимум", "узко-широко", "короткая голень"):
            full(name, dict(base, **CORNERS[name]))
    full("по умолчанию", base, save=True)
    for d in () if corners else (25, 28, 30, 34, 35):
        full(f"Ø штанги {d}", dict(base, shaft_diameter=d))
    for h in () if corners else (55, 70, 120, 165):
        full(f"высота крепления {h}", dict(base, mount_height=h))

    # 2. только оболочка — в разы быстрее
    for o in sh._mount_objects:
        o.hide_viewport = True
    sh.parts, sh._parts_cache, sh._mount_objects = [], [], []
    seen = set()

    def shell(group, label, deep=False, **kw):
        vals = dict(base, **kw)
        key = json.dumps(vals, sort_keys=True)
        if key in seen:
            return
        seen.add(key)
        r = {"group": group, "label": label, "values": vals}
        t0 = time.perf_counter()
        try:
            v, t, _ = sh.build(cat.engine_inputs(vals), "preview")
            v = v.astype(np.float64)
            r["size"] = [round(float(x) * 1000, 1) for x in np.ptp(v, axis=0)]
            r["open"], r["nonmanifold"] = edge_defects(np, t)
            r["hits"] = self_hits(np, v, t)
            g = [vals[f"girth_{i}"] / 1000 for i in (1, 2, 3, 4)]
            r["shape"] = section_shape(np, v, t, g, vals["leg_height"] / 1000)
            if deep:                       # с гнёздами под магниты — то, что уйдёт в печать
                v, t, _ = sh.build(cat.engine_inputs(vals), "final")
                r["final_open"], r["final_nonmanifold"] = edge_defects(np, t)
                from app.export.threemf import close_small_holes
                r["after_repair"] = edge_defects(np, close_small_holes(t.astype(np.int64)))[0]
        except Exception as exc:
            r["error"] = str(exc)
        r["sec"] = round(time.perf_counter() - t0, 1)
        rows.append(r)
        say(f"[{group}] {label}: " + ", ".join(f"{k}={r[k]}" for k in
            ("size", "open", "nonmanifold", "hits", "shape", "final_open", "final_nonmanifold", "after_repair", "error", "sec") if k in r))

    G = [base[f"girth_{i}"] for i in (1, 2, 3, 4)]
    shell("база", "по умолчанию", deep=True)
    for name, kw in CORNERS.items():
        shell("край", name, deep=True, **kw)
    if corners:
        say("ГОТОВО")
        return
    for k in (0.5, 0.6, 0.7, 0.8, 0.9, 1.15, 1.3, 1.5):
        shell("масштаб", f"все обхваты ×{k}", deep=True, **{f"girth_{i + 1}": round(g * k) for i, g in enumerate(G)})
    long = dict(shaft_length=250)          # длинная оболочка: видны все четыре уровня
    shell("длинная", "штанга 250", deep=True, **long)
    for i in (1, 2, 3, 4):
        for g in (100, 140, 180, 220, 260, 300, 350, 400, 450, 500, 560, 620, 700):
            shell(f"обхват {i}", f"{g} (штанга 250)", **long, **{f"girth_{i}": g})
    for h in (200, 250, 300, 350, 400, 500, 600, 700, 1000):
        shell("голень", f"высота {h}", leg_height=h)
        shell("голень", f"высота {h}, штанга 250", leg_height=h, **long)
    for s in (20, 100, 150, 200, 300, 350, 500):
        shell("штанга", f"{s}", deep=True, shaft_length=s)
    for a, b in ((0, 0), (0, 70), (80, 0), (20, 20), (150, 150), (300, 70), (80, 300)):
        shell("отступы", f"низ {a}, верх {b}", offset_bottom=a, offset_top=b)
    for c in (0, 5, 20, 50, 100, 130, 160, 180, 200, 300):
        shell("вырез", f"глубина {c}", deep=True, cutout_depth=c)
    for a in (1, 10, 30, 60, 90, 120, 180, 220, 270, 320, 360):
        shell("угол", f"{a}°", deep=True, cutout_angle=a)
    json.dump(rows, open(os.path.join(LOGS, "scan_limits.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    say("ГОТОВО")


def main() -> int:
    os.makedirs(LOGS, exist_ok=True)
    try:
        import bpy  # noqa: F401
        run_inside_blender()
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
    if "--" in sys.argv:
        run_inside_blender()
    else:
        sys.exit(main())
