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
            meta.update(getattr(engine, "last_meta", {}) or {})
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
        # Дополнительные объекты с входами (крепление) и детали, которые считаем и показываем
        self.extra = {}
        for alias, spec in (cfg.get("objects") or {}).items():
            o = bpy.data.objects[spec["object"]]
            self.extra[alias] = o.modifiers[spec["modifier"]]
        self.parts = [bpy.data.objects[n] for n in cfg.get("visible_objects", []) if n in bpy.data.objects]
        self.missing_parts = [n for n in cfg.get("visible_objects", []) if n not in bpy.data.objects]
        if cfg.get("hide_other_objects"):
            keep = {self.obj.name} | {o.name for o in self.parts}
            keep |= {m.id_data.name for m in self.extra.values()}
            for o in list(self.parts):              # родители деталей нужны для их положения
                q = o.parent
                while q is not None:
                    keep.add(q.name)
                    q = q.parent
            keep |= _referenced_objects([self.obj, *self.parts, *(m.id_data for m in self.extra.values())])
            for other in bpy.data.objects:
                if other.name not in keep:
                    other.hide_viewport = True     # не считаем в depsgraph
            for o in self.parts:
                o.hide_viewport = False
        # Всё, что нужно только креплению (детали, их оси и опоры). В черновике прячем целиком: у осей
        # драйверы читают модификатор основания, и видимая ось заставляет Blender пересчитать всё крепление.
        shell_needs = {self.obj.name} | _referenced_objects([self.obj])
        self._mount_objects = [o for o in bpy.data.objects
                               if o.name not in shell_needs and (o in self.parts or not o.hide_viewport)]
        self.mod = self.obj.modifiers[cfg["modifier"]]
        if self.mod.type != "NODES":
            raise TypeError(f"Модификатор {cfg['modifier']} не Geometry Nodes")
        # объект должен участвовать в расчёте depsgraph
        self.obj.hide_viewport = False
        try:
            self.obj.hide_set(False)
        except RuntimeError:
            pass
        self._widen_limits()
        self._base_visibility = {m.name: m.show_viewport for m in self.obj.modifiers}
        self._node_originals = {}       # "Узел/Вход" → исходное значение из .blend
        self._parts_cache = None        # сетки деталей крепления: [(имя, вершины, треугольники)]
        self._parts_inputs = None       # при каких входах они посчитаны
        self._mod_originals = {}        # "Модификатор.свойство" → исходное значение

    def _widen_limits(self):
        """Поднимает пределы входов из input_limits: Blender молча обрезает значение по пределу."""
        for key, (lo, hi) in (self.cfg.get("input_limits") or {}).items():
            alias, sep, sock = key.partition(":")
            mod = self.extra.get(alias) if sep else self.mod
            if mod is None:
                continue
            for item in mod.node_group.interface.items_tree:
                if getattr(item, "identifier", None) == (sock or key) and hasattr(item, "max_value"):
                    item.min_value = min(item.min_value, lo)
                    item.max_value = max(item.max_value, hi)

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
        off = tuple(q.get("disable_modifiers", []))        # начало имени: в конце моделлер пишет размеры
        for name in off:
            if not any(m.name.startswith(name) for m in self.obj.modifiers):
                warnings.append(f"Модификатор «{name}…» не найден: черновой вид будет считаться долго")
        for m in self.obj.modifiers:
            m.show_viewport = self._base_visibility.get(m.name, True) and not (off and m.name.startswith(off))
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
        warnings = [f"Деталь «{n}» не найдена в модели" for n in self.missing_parts]
        for key, value in inputs.items():
            if not self._set_input(key, value):
                warnings.append(f"Вход {key} не найден в модели")
        # Детали крепления огибают оболочку и пересчитываются секунды. В быстром превью
        # их не считаем (берём прошлые сетки), в полном качестве и при выгрузке — заново.
        cached = (self.cfg.get("quality", {}).get(quality, {}).get("parts") == "cached"
                  and self._parts_cache is not None)
        for o in self._mount_objects:
            if o.hide_viewport != cached:
                o.hide_viewport = cached
        if not cached:
            self._parts_cache = None
        warnings += self._apply_quality(quality)

        try:
            self.mod.node_group.interface_update(self.bpy.context)
        except Exception:
            pass
        self.obj.update_tag()
        t0 = time.perf_counter()
        depsgraph = self.bpy.context.evaluated_depsgraph_get()
        depsgraph.update()
        t_eval = time.perf_counter()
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
        tri = tri.reshape(-1, 3)
        self.last_meta = {"parts": {"shell_tris": int(nt)}}
        t_mesh = time.perf_counter()

        # Детали крепления: добавляем после оболочки (вьюпорт красит их отдельно, выгрузка их отбрасывает)
        if getattr(self, "_parts_cache", None) is None:
            self._parts_cache = self._eval_parts(depsgraph)
            self._parts_inputs = dict(inputs)
        t_parts = time.perf_counter()
        mount_co, grips = [], []
        all_co, all_tri, offset = [co], [tri], len(co)
        grip_names = set((self.cfg.get("fit_check") or {}).get("grip_objects", []))
        for name, c, t in self._parts_cache:
            mount_co.append(c)
            grips.append(name in grip_names)
            all_co.append(c)
            all_tri.append(t + offset)
            offset += len(c)
        # имена деталей и число треугольников — по ним выгрузка раскладывает 3MF на отдельные объекты
        self.last_meta["parts"]["items"] = [[name, int(len(t))] for name, _, t in self._parts_cache]
        # крепление из прошлого расчёта, а форма уже другая — окно его прячет до точной модели
        self.last_meta["parts"]["stale"] = bool(cached and self._parts_inputs != dict(inputs))
        if mount_co and self.cfg.get("fit_check"):
            try:
                fc = self.cfg["fit_check"]
                height = float(inputs.get("Socket_2", 0.45))
                pts = mount_co
                ring = fc.get("ring_inputs")
                if ring and any(grips):
                    inner = float(inputs.get(ring[0], 33.0)) + float(fc.get("ring_add_mm", 0.0))
                    wall = float(get_modifier_input(self.extra[ring[1].split(":")[0]], ring[1].split(":")[1]) or 4.7)
                    limit = (inner / 2 + wall + 0.5) / 1000.0
                    ax = np.array(fc.get("shaft_axis_mm", [0, 0]), dtype=np.float64) / 1000.0
                    pts = [c if not g else c[np.hypot(c[:, 0] - ax[0], c[:, 1] - ax[1]) <= limit]
                           for c, g in zip(mount_co, grips)]
                girths = [float(inputs[k]) for k in fc.get("girth_inputs", []) if k in inputs]
                self.last_meta["fit"] = fit_check(np, co, np.vstack(pts), fc, height, tri, girths or None)
            except Exception as exc:          # проверка не должна ломать показ модели
                warnings.append(f"Проверка крепления не выполнена: {exc}")
        t_fit = time.perf_counter()
        self.last_meta["timing_ms"] = {"depsgraph": round((t_eval - t0) * 1000), "shell_mesh": round((t_mesh - t_eval) * 1000),
                                       "parts": round((t_parts - t_mesh) * 1000), "fit": round((t_fit - t_parts) * 1000)}
        verts = np.vstack(all_co).astype(np.float32)
        return verts, np.vstack(all_tri).astype(np.int32), warnings

    def _eval_parts(self, depsgraph):
        """Сетки деталей крепления в мировых координатах. Кэшируются, пока не менялись входы крепления."""
        np = self.np
        out = []
        for o in self.parts:
            ev = o.evaluated_get(depsgraph)
            try:
                m = ev.to_mesh()
            except RuntimeError:
                continue
            try:
                m.calc_loop_triangles()
                n, k = len(m.vertices), len(m.loop_triangles)
                if n == 0 or k == 0:
                    continue
                c = np.empty(n * 3, dtype=np.float32)
                m.vertices.foreach_get("co", c)
                t = np.empty(k * 3, dtype=np.int32)
                m.loop_triangles.foreach_get("vertices", t)
            finally:
                ev.to_mesh_clear()
            w = np.array(ev.matrix_world, dtype=np.float64)
            c = c.reshape(-1, 3).astype(np.float64) @ w[:3, :3].T + w[:3, 3]
            out.append((o.name, c, t.reshape(-1, 3)))
        return out

    def _set_input(self, key: str, value) -> bool:
        """«Socket_N» → модификатор оболочки; «alias:Socket_N» → модификатор объекта из objects;
        «node:<узел>/<номер входа>» → значение входа узла в группе оболочки."""
        if key.startswith("node:"):
            node_name, _, idx = key[5:].rpartition("/")
            node = self.mod.node_group.nodes.get(node_name)
            if node is None or not idx.isdigit() or int(idx) >= len(node.inputs):
                return False
            sock = node.inputs[int(idx)]
            if not hasattr(sock, "default_value"):
                return False
            if sock.default_value != value:
                sock.default_value = float(value)
            return True
        alias, sep, sock = key.partition(":")
        if sep:
            mod = self.extra.get(alias)
            if mod is None:
                return False
            current = get_modifier_input(mod, sock)
            if current is None:
                return False
            if abs(float(current) - float(value)) > 1e-4:       # не трогаем крепление без нужды:
                set_modifier_input(mod, sock, value)             # его пересчёт — самое долгое
                mod.id_data.update_tag()
                self._parts_cache = None
            return True
        return set_modifier_input(self.mod, key, value)


LEVELS = (0.0, 0.45, 0.75, 1.0)      # уровни обхватов в модели


def _referenced_objects(objects) -> set:
    """Имена объектов, без которых модель посчитается неправильно: резаки и опоры из узлов
    «Информация об объекте» (в том числе во вложенных группах) и источники драйверов."""
    names, seen = set(), set()

    def walk(tree):
        if tree is None or tree.name in seen:
            return
        seen.add(tree.name)
        for node in tree.nodes:
            if node.bl_idname == "GeometryNodeObjectInfo":
                sock = node.inputs.get("Object")
                obj = getattr(sock, "default_value", None)
                if obj is not None:
                    names.add(obj.name)
            elif node.bl_idname == "GeometryNodeGroup":
                walk(node.node_tree)

    for o in objects:
        for m in getattr(o, "modifiers", []):
            if getattr(m, "type", "") == "NODES":
                walk(getattr(m, "node_group", None))
        ad = getattr(o, "animation_data", None)
        for d in (getattr(ad, "drivers", None) or []):
            for v in d.driver.variables:
                for t in v.targets:
                    if t.id is not None and getattr(t.id, "name", None):
                        names.add(t.id.name)
    return names


def section_points(np, verts, tris, z):
    """Точки пересечения сетки плоскостью Z = z (концы отрезков сечения)."""
    tz = verts[:, 2][tris]                                   # (T, 3)
    hit = (tz.min(axis=1) <= z) & (tz.max(axis=1) >= z)
    if not hit.any():
        return np.empty((0, 3))
    t = tris[hit]
    pts = []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        pa, pb = verts[t[:, a]], verts[t[:, b]]
        za, zb = pa[:, 2], pb[:, 2]
        cross = (za - z) * (zb - z) <= 0
        dz = zb - za
        ok = cross & (np.abs(dz) > 1e-12)
        k = ((z - za[ok]) / dz[ok])[:, None]
        pts.append(pa[ok] + (pb[ok] - pa[ok]) * k)
    return np.vstack(pts) if pts else np.empty((0, 3))


def fit_check(np, shell, mount, cfg: dict, height_m: float, shell_tris=None, girths=None) -> dict:
    """Помещается ли крепление внутрь оболочки.

    Режем оболочку и крепление горизонтальными сечениями по высоте крепления. В каждом
    сечении для каждого направления от оси штанги сравниваем вылет крепления (+ монтажный
    зазор) с расстоянием до внутренней стенки оболочки. Стенка учтена автоматически —
    берём ближайшую к оси поверхность, то есть внутреннюю. Направления без стенки
    (задний вырез) не проверяются.
    """
    ax = np.array(cfg.get("shaft_axis_mm", [0.0, 0.0]), dtype=np.float64) / 1000.0
    gap = float(cfg.get("gap_mm", 1.0)) / 1000.0
    step = float(cfg.get("step_mm", 2.0)) / 1000.0
    bins = int(cfg.get("bins", 72))
    z0, z1 = float(mount[:, 2].min()), float(mount[:, 2].max())
    top = float(shell[:, 2].max())
    out = {"ok": True, "gap_mm": round(gap * 1000, 2), "mount_z_mm": [round(z0 * 1000, 1), round(z1 * 1000, 1)]}
    if z1 > top + 1e-4 or z0 < float(shell[:, 2].min()) - 1e-4:
        out.update(ok=False, outside=True, shell_top_mm=round(top * 1000, 1))
        return out

    def polar(p):
        d = p[:, :2] - ax
        r = np.hypot(d[:, 0], d[:, 1])
        b = ((np.arctan2(d[:, 1], d[:, 0]) + np.pi) / (2 * np.pi) * bins).astype(np.int64) % bins
        return r, b

    if shell_tris is not None:          # только треугольники в полосе крепления — в разы быстрее
        tz = shell[:, 2][shell_tris]
        shell_tris = shell_tris[(tz.max(axis=1) >= z0 - step) & (tz.min(axis=1) <= z1 + step)]
    worst = None
    bad_z = []
    for z in np.arange(z0, z1 + step * 0.5, step):
        if shell_tris is not None:
            s = section_points(np, shell, shell_tris, z)
        else:
            s = shell[np.abs(shell[:, 2] - z) < step * 0.5]
        m = mount[np.abs(mount[:, 2] - z) <= step * 0.5]
        if len(s) == 0 or len(m) == 0:
            continue
        rs, bs = polar(s)
        rin = np.full(bins, np.inf)
        np.minimum.at(rin, bs, rs)
        rm, bm = polar(m)
        rout_m = np.full(bins, -np.inf)
        np.maximum.at(rout_m, bm, rm)
        mask = np.isfinite(rin) & np.isfinite(rout_m)
        if not mask.any():
            continue
        lack = (rout_m + gap - rin)[mask]
        k = float(lack.max())
        if k > 0:
            bad_z.append(float(z))
            if worst is None or k > worst[0]:
                # текущий обхват в этом сечении: периметр внешнего контура вокруг центра сечения
                c = s[:, :2].mean(axis=0)
                d = s[:, :2] - c
                ang = np.arctan2(d[:, 1], d[:, 0])
                rr = np.hypot(d[:, 0], d[:, 1])
                nb = 180
                ib = ((ang + np.pi) / (2 * np.pi) * nb).astype(np.int64) % nb
                rmax = np.full(nb, np.nan)
                np.fmax.at(rmax, ib, rr)
                th = (np.arange(nb) + 0.5) / nb * 2 * np.pi - np.pi
                ok = np.isfinite(rmax)
                px, py = rmax[ok] * np.cos(th[ok]), rmax[ok] * np.sin(th[ok])
                girth = float(np.hypot(np.diff(np.r_[px, px[:1]]), np.diff(np.r_[py, py[:1]])).sum())
                worst = (k, float(z), girth)
    if worst is not None:
        k, z, girth = worst
        frac = z / height_m if height_m > 0 else 0.0
        if girths and len(girths) == len(LEVELS):
            # обхват по замерам врача на этой высоте — понятнее, чем периметр сечения с бортиками
            girth = float(np.interp(min(max(frac, 0.0), 1.0), LEVELS, girths))
        need = girth + 2 * np.pi * k
        out.update(ok=False, lack_mm=round(k * 1000, 1), z_mm=round(z * 1000, 1),
                   z_from_mm=round(min(bad_z) * 1000, 1), z_to_mm=round(max(bad_z) * 1000, 1),
                   frac=round(frac, 3), girth_mm=round(girth * 1000), min_girth_mm=int(np.ceil(need * 1000 / 5.0) * 5))
    return out


if __name__ == "__main__":
    sys.exit(main())
