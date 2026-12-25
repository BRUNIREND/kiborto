# -*- coding: utf-8 -*-
"""Демо-воркер без Blender — только для разработки интерфейса и тестов.

Говорит по тому же протоколу, что и worker.py, но строит упрощённую
оболочку (лофт эллипсов) на NumPy. Включается явно: KIBORTO_ENGINE=demo.
Интерфейс показывает плашку «Демо-режим», чтобы его не спутали с реальным расчётом.
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np

from app.engine import protocol as P

# Раскладка входов как в «Косметическая оболочка №3.blend» от 23.12.2026 («Форма • 4 сечения»), метры
GIRTHS = ("Socket_3", "Socket_4", "Socket_5", "Socket_6")
RATIOS = ("Socket_9", "Socket_10", "Socket_11", "Socket_12")
LEVELS = (0.0, 0.45, 0.75, 1.0)


def build_demo(inputs: dict, segments: int = 96, rows: int = 60):
    girth = np.array([max(float(inputs.get(k, 0.3)), 0.01) for k in GIRTHS])
    ratio = np.array([float(inputs.get(k, 1.0)) or 1.0 for k in RATIOS])
    height = max(float(inputs.get("Socket_2", 0.45)), 0.01)
    # высота оболочки = прямой участок штанги + нижний и верхний отступы (мм), но не выше голени
    shell_mm = (float(inputs.get("Socket_23", 250.0)) + float(inputs.get("Socket_31", 75.0))
                + float(inputs.get("Socket_32", 107.0)))
    pct = min(max(shell_mm / 1000.0 / height, 0.01), 1.0)
    thickness = 0.002

    z_levels = height * np.array(LEVELS)
    z = np.linspace(0.0, height * pct, rows)
    g = np.interp(z, z_levels, girth)
    r = np.interp(z, z_levels, ratio)
    # приближённо: обхват эллипса ~ π·(a+b), a = r·b
    b = g / (np.pi * (1.0 + r))
    a = r * b

    # верхний край со скосом спереди, как на макете
    t = np.linspace(0, 2 * np.pi, segments, endpoint=False)
    front = (1 + np.cos(t)) / 2                        # 1 — перед, 0 — зад
    cut = height * pct * (1 - 0.18 * front)

    def ring(scale):
        zz = np.minimum(z[:, None] * np.ones_like(t)[None, :], cut[None, :])
        x = (a[:, None] * scale) * np.cos(t)[None, :]
        y = (b[:, None] * scale) * np.sin(t)[None, :]
        return np.stack([x, y, zz], axis=-1).reshape(-1, 3)

    outer = ring(1.0)
    inner_scale = np.clip(1 - thickness / np.maximum(b, 1e-3), 0.5, 0.99)[:, None]
    zz = np.minimum(z[:, None] * np.ones_like(t)[None, :], cut[None, :])
    inner = np.stack([a[:, None] * inner_scale * np.cos(t), b[:, None] * inner_scale * np.sin(t), zz],
                     axis=-1).reshape(-1, 3)
    verts = np.vstack([outer, inner])
    n = rows * segments

    def idx(i, j, off=0):
        return off + i * segments + (j % segments)

    faces = []
    for i in range(rows - 1):
        for j in range(segments):
            faces += [(idx(i, j), idx(i, j + 1), idx(i + 1, j + 1)), (idx(i, j), idx(i + 1, j + 1), idx(i + 1, j))]
            faces += [(idx(i, j, n), idx(i + 1, j + 1, n), idx(i, j + 1, n)), (idx(i, j, n), idx(i + 1, j, n), idx(i + 1, j + 1, n))]
    for i in (0, rows - 1):
        for j in range(segments):
            q = (idx(i, j), idx(i, j + 1), idx(i, j + 1, n), idx(i, j, n))
            if i == 0:
                faces += [(q[0], q[2], q[1]), (q[0], q[3], q[2])]
            else:
                faces += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
    return verts.astype(np.float32), np.array(faces, dtype=np.int32)


MOUNT_PARTS = ("GN • Основание", "GN • Створка", "Кулачок • рычаг", "Кулачок • скоба",
               "Pad_A", "Pad_B", "Pad_C", "Pad_D")
AXIS = (-0.0088, 0.0)      # ось штанги в плане, как в .blend


def build_mount(inputs: dict, segments: int = 48):
    """Упрощённое крепление: кольцо (внутренний Ø = штанга + 3,8 мм, стенка 4,7 мм, высота 20 мм)
    из замкнутых слоёв — по числу печатаемых деталей."""
    inner = (float(inputs.get("mount:Socket_13", 33.0)) + 3.8) / 2000.0
    outer = inner + 0.0047
    zc = float(inputs.get("mount:Socket_6", 65.0)) / 1000.0
    t = np.linspace(0, 2 * np.pi, segments, endpoint=False)
    n, rings, f = segments, [], []
    step = 0.02 / len(MOUNT_PARTS)
    for layer in range(len(MOUNT_PARTS)):
        z0 = zc - 0.01 + layer * step
        for r in (outer, inner):
            for z in (z0, z0 + step):
                rings.append(np.stack([AXIS[0] + r * np.cos(t), AXIS[1] + r * np.sin(t), np.full_like(t, z)], 1))
        base = layer * 4
        for a, b in ((0, 1), (3, 2), (1, 3), (2, 0)):       # полосы между кольцами слоя
            a, b = (base + a) * n, (base + b) * n
            for j in range(n):
                k = (j + 1) % n
                f.extend([(a + j, a + k, b + k), (a + j, b + k, b + j)])
    return np.vstack(rings).astype(np.float32), np.array(f, dtype=np.int32)


def main(argv=None) -> int:
    proto_out = os.fdopen(os.dup(1), "wb", buffering=0)
    os.dup2(2, 1)
    sys.stdout = sys.stderr
    proto_in = sys.stdin.buffer
    proto_out.write(b"demo engine starting\n\n" + P.READY_MARKER)
    P.write_json(proto_out, P.HELO, {"engine": "demo", "version": "demo", "blend": "", "inputs": {}})
    delay = float(os.environ.get("KIBORTO_DEMO_DELAY", "0.05"))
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
        t0 = time.perf_counter()
        time.sleep(delay)
        try:
            inputs = req.get("inputs", {})
            v, f = build_demo(inputs)
            mv, mf = build_mount(inputs)
            meta = {"elapsed_ms": round((time.perf_counter() - t0) * 1000, 1),
                    "quality": req.get("quality", "preview"), "warnings": [],
                    "parts": {"shell_tris": int(len(f)), "items": [[n, int(len(q))] for n, q in zip(MOUNT_PARTS, np.array_split(mf, len(MOUNT_PARTS)))]}}
            from app.engine.worker import fit_check
            meta["fit"] = fit_check(np, v.astype(np.float64), mv.astype(np.float64),
                                    {"shaft_axis_mm": [AXIS[0] * 1000, AXIS[1] * 1000], "gap_mm": 1.0},
                                    float(inputs.get("Socket_2", 0.45)), f,
                                    [float(inputs.get(k, 0.3)) for k in GIRTHS])
            f = np.vstack([f, mf + len(v)])
            v = np.vstack([v, mv])
            P.write_frame(proto_out, P.MESH, P.pack_mesh(int(req.get("seq", 0)), v, f, meta))
        except Exception as exc:  # pragma: no cover
            P.write_json(proto_out, P.FAIL, {"seq": req.get("seq", 0), "message": str(exc), "details": ""})


if __name__ == "__main__":
    sys.exit(main())
