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

# Раскладка входов как в Косметическая_оболочка_3.blend («Форма • 4 сечения»), метры
GIRTHS = ("Socket_3", "Socket_4", "Socket_5", "Socket_6")
RATIOS = ("Socket_9", "Socket_10", "Socket_11", "Socket_12")
LEVELS = (0.0, 0.42, 0.78, 1.0)


def build_demo(inputs: dict, segments: int = 96, rows: int = 60):
    girth = np.array([max(float(inputs.get(k, 0.3)), 0.01) for k in GIRTHS])
    ratio = np.array([float(inputs.get(k, 1.0)) or 1.0 for k in RATIOS])
    height = max(float(inputs.get("Socket_2", 0.45)), 0.01)
    residual = float(inputs.get("Socket_22", height * 1000.0)) / 1000.0      # мм → м
    pct = min(max(residual / height, 0.01), 1.0)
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
            v, f = build_demo(req.get("inputs", {}))
            meta = {"elapsed_ms": round((time.perf_counter() - t0) * 1000, 1),
                    "quality": req.get("quality", "preview"), "warnings": []}
            P.write_frame(proto_out, P.MESH, P.pack_mesh(int(req.get("seq", 0)), v, f, meta))
        except Exception as exc:  # pragma: no cover
            P.write_json(proto_out, P.FAIL, {"seq": req.get("seq", 0), "message": str(exc), "details": ""})


if __name__ == "__main__":
    sys.exit(main())
