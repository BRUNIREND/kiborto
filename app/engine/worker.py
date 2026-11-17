# -*- coding: utf-8 -*-
"""Геометрический воркер: живёт внутри Blender (bpy) без интерфейса.

Запуск (выбирает app/engine/locate.py):
  • модуль bpy:      python -m app.engine.worker --config params.json
  • сборка:          Kiborto.exe --geometry-worker --config params.json
  • Blender 5.x:     blender -b --factory-startup --python worker.py -- --root <repo> --config params.json

Воркер открывает .blend, подставляет входы Geometry Nodes, считает модель
и отдаёт треугольный меш по протоколу из protocol.py.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import traceback


def _args(argv):
    if argv is None:
        argv = sys.argv[1:]
    if "--" in argv:                       # режим blender --python worker.py -- ...
        argv = argv[argv.index("--") + 1:]
    p = argparse.ArgumentParser()
    p.add_argument("--config", required=True)
    p.add_argument("--root", default=None)
    p.add_argument("--blend", default=None)
    return p.parse_known_args(argv)[0]


def main(argv=None) -> int:
    args = _args(argv)
    if args.root and args.root not in sys.path:
        sys.path.insert(0, args.root)

    # Канал протокола — копия stdout; сам stdout (и printf из C-кода Blender)
    # уводим в stderr, чтобы шум не попадал в бинарные кадры.
    proto_out = os.fdopen(os.dup(1), "wb", buffering=0)
    os.dup2(2, 1)
    sys.stdout = sys.stderr
    proto_in = sys.stdin.buffer

    from app.engine import protocol as P

    proto_out.write(b"\n" + P.READY_MARKER)

    def fail(seq, message, details=""):
        P.write_json(proto_out, P.FAIL, {"seq": seq, "message": message, "details": details})

    try:
        import bpy  # noqa: F401
        import numpy as np
    except Exception:
        fail(-1, "Модуль Blender (bpy) недоступен", traceback.format_exc())
        return 2

    try:
        with open(args.config, encoding="utf-8") as f:
            cfg = json.load(f)["engine"]
        blend = args.blend or cfg["blend_file"]
        if not os.path.isabs(blend) and args.root:
            blend = os.path.join(args.root, blend)
        engine = BlenderShell(bpy, np, blend, cfg)
    except Exception as exc:
        fail(-1, f"Не удалось открыть модель оболочки: {exc}", traceback.format_exc())
        return 3

    P.write_json(proto_out, P.HELO, {
        "engine": "blender",
        "version": bpy.app.version_string,
        "blend": os.path.basename(blend),
        "inputs": engine.input_names(),
    })

    while True:
        try:
            kind, payload = P.read_frame(proto_in)
        except EOFError:
            return 0
        if kind == P.QUIT:
            return 0
        if kind != P.BULD:
            continue
        req = json.loads(payload.decode("utf-8"))
        seq = int(req.get("seq", 0))
        t0 = time.perf_counter()
        try:
            verts, tris, warnings = engine.build(req.get("inputs", {}), req.get("quality", "preview"))
            meta = {"elapsed_ms": round((time.perf_counter() - t0) * 1000, 1),
                    "quality": req.get("quality", "preview"), "warnings": warnings}
            P.write_frame(proto_out, P.MESH, P.pack_mesh(seq, verts, tris, meta))
        except Exception as exc:
            fail(seq, f"Ошибка расчёта модели: {exc}", traceback.format_exc())


class BlenderShell:
    """Обёртка над объектом с модификатором Geometry Nodes."""

    def __init__(self, bpy, np, blend_path: str, cfg: dict):
        self.bpy, self.np, self.cfg = bpy, np, cfg
        if not os.path.exists(blend_path):
            raise FileNotFoundError(blend_path)
        bpy.ops.wm.open_mainfile(filepath=blend_path, load_ui=False)
        self.obj = bpy.data.objects[cfg["object"]]
        self.mod = self.obj.modifiers[cfg["modifier"]]
        if self.mod.type != "NODES":
            raise TypeError(f"Модификатор {cfg['modifier']} не Geometry Nodes")
        # объект должен участвовать в расчёте depsgraph
        self.obj.hide_viewport = False
        try:
            self.obj.hide_set(False)
        except RuntimeError:
            pass
        self._base_visibility = {m.name: m.show_viewport for m in self.obj.modifiers}

    def input_names(self):
        names = {}
        group = self.mod.node_group
        for item in group.interface.items_tree:
            if getattr(item, "item_type", "") == "SOCKET" and item.in_out == "INPUT":
                names[item.identifier] = item.name
        return names

    def _apply_quality(self, quality: str) -> None:
        off = set(self.cfg.get("quality", {}).get(quality, {}).get("disable_modifiers", []))
        for m in self.obj.modifiers:
            m.show_viewport = self._base_visibility.get(m.name, True) and m.name not in off

    def build(self, inputs: dict, quality: str):
        np = self.np
        warnings = []
        keys = set(self.mod.keys())
        for key, value in inputs.items():
            if key not in keys:
                warnings.append(f"Вход {key} не найден в модификаторе")
                continue
            current = self.mod[key]
            if isinstance(current, bool):
                self.mod[key] = bool(value)
            elif isinstance(current, int):
                self.mod[key] = int(round(value))
            else:
                self.mod[key] = float(value)
        self._apply_quality(quality)

        try:
            self.mod.node_group.interface_update(self.bpy.context)
        except Exception:
            pass
        self.obj.update_tag()
        depsgraph = self.bpy.context.evaluated_depsgraph_get()
        depsgraph.update()
        evaluated = self.obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        try:
            mesh.calc_loop_triangles()
            nv, nt = len(mesh.vertices), len(mesh.loop_triangles)
            co = np.empty(nv * 3, dtype=np.float32)
            mesh.vertices.foreach_get("co", co)
            tri = np.empty(nt * 3, dtype=np.int32)
            mesh.loop_triangles.foreach_get("vertices", tri)
        finally:
            evaluated.to_mesh_clear()
        mw = np.array(self.obj.matrix_world, dtype=np.float64)
        co = co.reshape(-1, 3).astype(np.float64) @ mw[:3, :3].T + mw[:3, 3]
        return co.astype(np.float32), tri.reshape(-1, 3), warnings


if __name__ == "__main__":
    sys.exit(main())
