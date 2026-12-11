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


def _coerce(current, value):
    if isinstance(current, bool):
        return bool(value)
    if isinstance(current, int):
        return int(round(value))
    return float(value)


def set_modifier_input(mod, key: str, value) -> bool:
    """Записывает вход Geometry Nodes. Возвращает False, если такого входа нет.

    Blender 5.2+: modifier.properties.inputs.<Socket_N>.value
    Blender ≤ 5.1: modifier["Socket_N"]
    """
    props = getattr(mod, "properties", None)
    inputs = getattr(props, "inputs", None) if props is not None else None
    if inputs is not None:
        item = getattr(inputs, key, None)
        if item is None or not hasattr(item, "value"):
            return False
        item.value = _coerce(item.value, value)
        return True
    try:
        current = mod[key]
    except (KeyError, TypeError):
        return False
    mod[key] = _coerce(current, value)
    return True


def get_modifier_input(mod, key: str):
    props = getattr(mod, "properties", None)
    inputs = getattr(props, "inputs", None) if props is not None else None
    if inputs is not None:
        item = getattr(inputs, key, None)
        return getattr(item, "value", None)
    try:
        return mod[key]
    except (KeyError, TypeError):
        return None


class BlenderShell:
    """Обёртка над объектом с модификатором Geometry Nodes."""

    def __init__(self, bpy, np, blend_path: str, cfg: dict):
        self.bpy, self.np, self.cfg = bpy, np, cfg
        if not os.path.exists(blend_path):
            raise FileNotFoundError(blend_path)
        bpy.ops.wm.open_mainfile(filepath=blend_path, load_ui=False)
        self.obj = bpy.data.objects[cfg["object"]]
        if cfg.get("hide_other_objects"):
            for other in bpy.data.objects:
                if other is not self.obj:
                    other.hide_viewport = True     # не считаем в depsgraph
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
        self._node_originals = {}       # "Узел/Вход" → исходное значение из .blend
        self._mod_originals = {}        # "Модификатор.свойство" → исходное значение

    def input_names(self):
        names = {}
        group = self.mod.node_group
        for item in group.interface.items_tree:
            if getattr(item, "item_type", "") == "SOCKET" and item.in_out == "INPUT":
                names[item.identifier] = item.name
        return names

    def _apply_quality(self, quality: str) -> list:
        """Включает/выключает модификаторы и меняет входы узлов для уровня качества.
        Все изменения только в памяти: .blend на диске не меняется."""
        warnings = []
        q = self.cfg.get("quality", {}).get(quality, {})
        off = set(q.get("disable_modifiers", []))
        for m in self.obj.modifiers:
            m.show_viewport = self._base_visibility.get(m.name, True) and m.name not in off
        wanted = dict(q.get("node_inputs", {}))
        for key in list(self._node_originals):
            if key not in wanted:
                wanted[key] = self._node_originals[key]       # вернуть значение из .blend
        wanted_mod = dict(q.get("modifier_props", {}))
        for key in list(self._mod_originals):
            wanted_mod.setdefault(key, self._mod_originals[key])
        for key, value in wanted_mod.items():
            mod_name, _, attr = key.partition(".")
            m = self.obj.modifiers.get(mod_name) if hasattr(self.obj.modifiers, "get") else None
            if m is None or not hasattr(m, attr):
                warnings.append(f"Свойство {key} не найдено")
                continue
            if key not in self._mod_originals:
                self._mod_originals[key] = getattr(m, attr)
            if getattr(m, attr) != value:
                setattr(m, attr, value)
        nodes = self.mod.node_group.nodes
        for key, value in wanted.items():
            node_name, _, socket_name = key.partition("/")
            node = nodes.get(node_name)
            sock = node.inputs.get(socket_name) if node is not None else None
            if sock is None or not hasattr(sock, "default_value"):
                warnings.append(f"Узел/вход {key} не найден")
                continue
            if key not in self._node_originals:
                self._node_originals[key] = sock.default_value
            if sock.default_value != value:
                sock.default_value = value
        return warnings

    def build(self, inputs: dict, quality: str):
        np = self.np
        warnings = []
        for key, value in inputs.items():
            if not set_modifier_input(self.mod, key, value):
                warnings.append(f"Вход {key} не найден в модификаторе")
        warnings += self._apply_quality(quality)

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
        if nt == 0:
            raise ValueError("модель получилась пустой при этих значениях")
        mw = np.array(self.obj.matrix_world, dtype=np.float64)
        co = co.reshape(-1, 3).astype(np.float64) @ mw[:3, :3].T + mw[:3, 3]
        return co.astype(np.float32), tri.reshape(-1, 3), warnings


if __name__ == "__main__":
    sys.exit(main())
