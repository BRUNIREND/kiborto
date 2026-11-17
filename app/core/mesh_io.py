# -*- coding: utf-8 -*-
"""Запись меша в бинарный STL без сторонних зависимостей."""
from __future__ import annotations

from pathlib import Path

import numpy as np


def write_stl(path: Path | str, vertices: np.ndarray, triangles: np.ndarray,
              scale: float = 1.0, header: str = "Kiborto shell") -> None:
    """vertices: (N, 3) float, triangles: (M, 3) int. scale — множитель координат."""
    v = np.asarray(vertices, dtype=np.float64) * float(scale)
    t = np.asarray(triangles, dtype=np.int64)
    tri = v[t]                                           # (M, 3, 3)
    normals = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    lengths = np.linalg.norm(normals, axis=1, keepdims=True)
    normals = np.divide(normals, lengths, out=np.zeros_like(normals), where=lengths > 0)

    record = np.zeros(len(t), dtype=np.dtype([
        ("normal", "<f4", (3,)), ("v", "<f4", (3, 3)), ("attr", "<u2")]))
    record["normal"] = normals
    record["v"] = tri
    head = header.encode("ascii", "replace")[:80].ljust(80, b"\0")
    with open(Path(path), "wb") as f:   # open() корректно работает с кириллицей в пути
        f.write(head)
        f.write(np.uint32(len(t)).tobytes())
        f.write(record.tobytes())
