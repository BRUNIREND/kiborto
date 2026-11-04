# -*- coding: utf-8 -*-
"""
Алгоритм построения 3D-меша гильзы.

Логика:
  - Для каждого активного кольца вычисляется эллиптическое сечение
    по параметрам (обхват + соотношение осей).
  - Сечения расставляются по высоте (Z-ось).
  - Между сечениями строится лофт (соединяем полосы quad-граней).
  - Результат: vertices (N,3) и faces (M,3) для треугольного меша.
"""
import numpy as np
from typing import List, Tuple
from app.models.params import GilzaParams, RingParams


def ellipse_from_circumference(circumference_mm: float, ratio: float, segments: int) -> np.ndarray:
    """
    Строит точки эллипса по обхвату и соотношению осей.

    Обхват эллипса ≈ π * (3(a+b) - sqrt((3a+b)(a+3b))) [формула Рамануджана]
    Но для простоты используем: C = π * (a + b) * (1 + 3h/(10 + sqrt(4-3h)))
    где h = ((a-b)/(a+b))^2

    Проще: задаём b, a = ratio * b, итерируем пока C не сойдётся.
    ratio = a/b (a — большая полуось, b — малая).
    """
    # Приближение: C ≈ π*(a+b) для малых эксцентриситетов
    # Точнее через итерацию
    C = circumference_mm  # в мм

    # Начальное приближение: круг
    r0 = C / (2 * np.pi)
    # b — малая полуось, a = ratio * b
    # C = π*(a+b)*approx_factor
    # a + b = b*(ratio+1)
    # b = C / (π * (ratio+1)) — грубо
    b = C / (np.pi * (ratio + 1))
    a = ratio * b

    # Уточнение через формулу Рамануджана
    for _ in range(10):
        h = ((a - b) / (a + b)) ** 2
        C_calc = np.pi * (a + b) * (1 + 3 * h / (10 + np.sqrt(4 - 3 * h)))
        scale = C / C_calc
        a *= scale
        b *= scale

    # Точки эллипса
    t = np.linspace(0, 2 * np.pi, segments, endpoint=False)
    x = a * np.cos(t)
    y = b * np.sin(t)
    return np.column_stack([x, y])


def compute_ring_heights(params: GilzaParams) -> List[float]:
    """
    Вычисляет Z-позиции колец.

    Равномерно распределяем кольца по высоте гильзы.
    Высота гильзы = shin_percent% от circumference / (2*pi) * некий коэффициент.
    """
    n = params.num_rings
    # Общая высота гильзы: приближение — из обхвата голени
    total_height = params.circumference * (params.shin_percent / 100.0) * 0.4
    total_height = max(total_height, 50.0)  # минимум 50 мм

    if n == 1:
        return [0.0]
    heights = [i * total_height / (n - 1) for i in range(n)]
    # Учитываем параметр Высота как смещение
    heights = [h + params.height for h in heights]
    return heights


def build_gilza_mesh(params: GilzaParams) -> Tuple[np.ndarray, np.ndarray]:
    """
    Строит меш гильзы (лофт между кольцами).

    Returns:
        vertices: (N, 3) float array
        faces: (M, 3) int array (треугольники)
    """
    segments = params.segments
    active_rings = params.active_rings()
    n_rings = len(active_rings)
    heights = compute_ring_heights(params)

    if n_rings < 1:
        return np.zeros((0, 3)), np.zeros((0, 3), dtype=int)

    # --- Строим профили (2D точки каждого кольца) ---
    profiles_2d = []
    for ring in active_rings:
        pts = ellipse_from_circumference(ring.circumference, ring.shape_ratio, segments)
        profiles_2d.append(pts)

    # --- Собираем 3D вершины ---
    # Внешняя поверхность
    outer_verts = []
    for i, (pts2d, z) in enumerate(zip(profiles_2d, heights)):
        z_arr = np.full((segments, 1), z)
        ring_3d = np.hstack([pts2d, z_arr])
        outer_verts.append(ring_3d)

    # Внутренняя поверхность (уменьшенная на толщину)
    inner_verts = []
    thickness = params.thickness
    for i, (ring, z) in enumerate(zip(active_rings, heights)):
        # Уменьшаем обхват на 2*π*thickness
        inner_circ = max(ring.circumference - 2 * np.pi * thickness, 10.0)
        pts2d = ellipse_from_circumference(inner_circ, ring.shape_ratio, segments)
        z_arr = np.full((segments, 1), z)
        ring_3d = np.hstack([pts2d, z_arr])
        inner_verts.append(ring_3d)

    # --- Индексы ---
    # outer: кольца 0..n_rings-1, каждое segments вершин
    # inner: кольца n_rings..2*n_rings-1
    all_rings = outer_verts + inner_verts  # 2*n_rings колец
    vertices = np.vstack(all_rings)  # (2*n_rings*segments, 3)

    def outer_idx(ring_i, seg_j):
        return ring_i * segments + (seg_j % segments)

    def inner_idx(ring_i, seg_j):
        return (n_rings + ring_i) * segments + (seg_j % segments)

    faces = []

    def add_quad(a, b, c, d):
        """Quad → 2 треугольника."""
        faces.append([a, b, c])
        faces.append([a, c, d])

    # --- Боковые грани (внешняя поверхность) ---
    for i in range(n_rings - 1):
        for j in range(segments):
            a = outer_idx(i, j)
            b = outer_idx(i, j + 1)
            c = outer_idx(i + 1, j + 1)
            d = outer_idx(i + 1, j)
            add_quad(a, b, c, d)

    # --- Боковые грани (внутренняя поверхность, нормаль внутрь) ---
    for i in range(n_rings - 1):
        for j in range(segments):
            a = inner_idx(i, j)
            b = inner_idx(i, j + 1)
            c = inner_idx(i + 1, j + 1)
            d = inner_idx(i + 1, j)
            add_quad(d, c, b, a)  # reversed

    # --- Нижнее кольцо (дно — соединяем внешнее с внутренним) ---
    for j in range(segments):
        a = outer_idx(0, j)
        b = outer_idx(0, j + 1)
        c = inner_idx(0, j + 1)
        d = inner_idx(0, j)
        add_quad(a, b, c, d)

    # --- Верхнее кольцо ---
    top = n_rings - 1
    for j in range(segments):
        a = outer_idx(top, j)
        b = outer_idx(top, j + 1)
        c = inner_idx(top, j + 1)
        d = inner_idx(top, j)
        add_quad(d, c, b, a)  # reversed

    faces_arr = np.array(faces, dtype=np.int32)
    return vertices, faces_arr


def build_pyvista_mesh(params: GilzaParams):
    """
    Строит PyVista-совместимый меш для отображения в 3D-вьюпорте.
    """
    import pyvista as pv
    vertices, faces = build_gilza_mesh(params)
    if len(faces) == 0:
        return pv.PolyData()

    # PyVista формат: [3, i0, i1, i2, 3, i3, i4, i5, ...]
    n_faces = len(faces)
    face_arr = np.hstack([
        np.full((n_faces, 1), 3, dtype=np.int32),
        faces
    ]).ravel()

    mesh = pv.PolyData(vertices.astype(np.float32), face_arr)
    mesh.compute_normals(inplace=True)
    return mesh
