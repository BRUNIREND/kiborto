# -*- coding: utf-8 -*-
"""
Экспорт меша гильзы в STL и OBJ.
Поддержка кириллических путей на Windows.
"""
import os
import sys
import numpy as np
from app.models.params import GilzaParams
from app.core.gilza_builder import build_gilza_mesh


def _safe_path(filepath: str) -> str:
    """Нормализует путь, обеспечивая корректную работу с кириллицей."""
    return os.path.normpath(filepath)


def export_stl(params: GilzaParams, filepath: str) -> bool:
    """Экспортирует гильзу в STL."""
    try:
        from stl import mesh as stl_mesh
        filepath = _safe_path(filepath)
        vertices, faces = build_gilza_mesh(params)

        gilza = stl_mesh.Mesh(np.zeros(len(faces), dtype=stl_mesh.Mesh.dtype))
        for i, f in enumerate(faces):
            for j in range(3):
                gilza.vectors[i][j] = vertices[f[j]]

        # На Windows numpy-stl корректно работает с unicode-путями
        gilza.save(filepath)
        return True
    except Exception as e:
        print(f"STL export error: {e}", file=sys.stderr)
        return False


def export_obj(params: GilzaParams, filepath: str) -> bool:
    """Экспортирует гильзу в OBJ."""
    try:
        filepath = _safe_path(filepath)
        vertices, faces = build_gilza_mesh(params)

        # Открываем с явной кодировкой UTF-8
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write("# Gilza export\n")
            f.write(f"# Rings: {params.num_rings}\n\n")
            for v in vertices:
                f.write(f"v {v[0]:.4f} {v[1]:.4f} {v[2]:.4f}\n")
            f.write("\n")
            for face in faces:
                f.write(f"f {face[0]+1} {face[1]+1} {face[2]+1}\n")
        return True
    except Exception as e:
        print(f"OBJ export error: {e}", file=sys.stderr)
        return False
