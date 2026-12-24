# -*- coding: utf-8 -*-
"""Запись 3MF: отдельный объект на каждую деталь, раскладка по столам.

Универсальный вариант — чистый 3MF Core (только геометрия). С профилем печати файл
собирается как проект OrcaSlicer / Bambu Studio: крепление на первом столе, оболочка
на втором, у каждого объекта свой материал — как в файле печати от моделлера.
"""
from __future__ import annotations

import json
import uuid
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import List, Sequence
from xml.sax.saxutils import quoteattr

import numpy as np

from app.core.params import fmt
from app.export.print_profiles import SETTINGS_FILE, PrintProfile

CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
PROD = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"
REL_MODEL = "http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"
XML = '<?xml version="1.0" encoding="UTF-8"?>\n'
PLATE_GAP = 1.2        # OrcaSlicer ставит столы с шагом 1,2 ширины стола


@dataclass
class PrintObject:
    name: str
    material: str
    vertices: np.ndarray      # (N, 3), мм
    triangles: np.ndarray     # (M, 3)
    plate: int = 0

    def __post_init__(self):
        """Только свои вершины, центр в нуле — так же хранят объекты слайсеры."""
        used, inv = np.unique(np.asarray(self.triangles, dtype=np.int64), return_inverse=True)
        v = np.asarray(self.vertices, dtype=np.float64)[used]
        self.triangles = inv.reshape(-1, 3)
        self.vertices = v - (v.max(axis=0) + v.min(axis=0)) / 2
        self.triangles = close_small_holes(self.triangles)

    @property
    def size(self) -> np.ndarray:
        return np.ptp(self.vertices, axis=0)


def open_edges(tris: np.ndarray) -> np.ndarray:
    """Направленные рёбра, у которых нет пары: край дырки в сетке."""
    e = np.vstack([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]])
    key = e.min(axis=1) << 32 | e.max(axis=1)
    _, inv, cnt = np.unique(key, return_inverse=True, return_counts=True)
    return e[cnt[inv.ravel()] == 1]


def close_small_holes(tris: np.ndarray, limit: int = 16) -> np.ndarray:
    """Заделывает дырки в несколько рёбер. Их изредка оставляет булева операция гнёзд
    под магниты; слайсер на такой сетке ругается или чинит её по-своему."""
    edges = open_edges(tris)
    if not len(edges):
        return tris
    nxt = {int(b): int(a) for a, b in edges}        # обход навстречу соседним треугольникам
    if len(nxt) != len(edges):
        return tris                                 # края сходятся в одной точке — не гадаем
    extra = []
    while nxt:
        start, cur = next(iter(nxt.items()))
        del nxt[start]
        loop = [start]
        while cur != start:
            loop.append(cur)
            if cur not in nxt:
                return tris
            cur = nxt.pop(cur)
        if not 3 <= len(loop) <= limit:
            return tris
        extra += [(loop[0], loop[i], loop[i + 1]) for i in range(1, len(loop) - 1)]
    return np.vstack([tris, np.array(extra, dtype=tris.dtype)])


def build_objects(vertices, triangles, meta: dict, spec: dict, scale: float, with_mount: bool) -> List[PrintObject]:
    """Меш движка (оболочка + детали подряд) → объекты для печати по engine.print из params.json."""
    parts = meta.get("parts") or {}
    n = int(parts.get("shell_tris") or len(triangles))
    v = np.asarray(vertices, dtype=np.float64) * scale
    out = []
    if with_mount:
        want = {p["object"]: p for p in spec["mount"]}
        offset, got = n, {}
        for name, count in parts.get("items") or []:
            if name in want:
                got[name] = PrintObject(want[name]["name"], want[name]["material"], v, triangles[offset:offset + count],
                                        plate=want[name].get("plate", 0))
            offset += count
        missing = [p["name"] for p in spec["mount"] if p["object"] not in got]
        if missing:
            raise ValueError("в модели нет деталей: " + ", ".join(missing))
        out = [got[p["object"]] for p in spec["mount"]]
    out.append(PrintObject(spec["shell"]["name"], spec["shell"]["material"], v, triangles[:n],
                           plate=spec["shell"].get("plate", 1) if out else 0))
    return sorted(out, key=lambda o: o.plate)


def mesh_problems(objects: Sequence[PrintObject]) -> List[str]:
    return [f"В сетке «{o.name}» остались дырки — проверьте деталь в слайсере."
            for o in objects if len(open_edges(o.triangles))]


def check_printer(objects: Sequence[PrintObject], profile: PrintProfile) -> List[str]:
    """Что не помещается в область печати или не нашлось в профиле."""
    if profile.universal:
        return mesh_problems(objects)
    problems = mesh_problems(objects)
    bed, height = profile.bed(), profile.height()
    for o in objects:
        x, y, z = o.size
        if height and z > height + 0.05:       # ровно в размер — помещается
            problems.append(f"«{o.name}» выше области печати: {fmt(round(z, 1))} мм при {fmt(height)} мм у принтера.")
        if bed and (x > bed[2] or y > bed[3]):
            problems.append(f"«{o.name}» шире стола: {x:.0f} × {y:.0f} мм при {bed[2]:.0f} × {bed[3]:.0f} мм.")
    lost = sorted({o.material for o in objects if profile.extruder(o.material) is None})
    if lost:
        problems.append(f"В профиле нет материала {', '.join(lost)} — выберите его в слайсере.")
    return problems


def _positions(objects: Sequence[PrintObject], bed) -> List[np.ndarray]:
    """Центры объектов. Один объект — в середине стола, несколько — по сетке; мелочь — кучно
    в середине, чтобы сопло не тянуло нити через весь стол. Столы — рядами, как в слайсере."""
    out: List[np.ndarray] = [np.zeros(3) for _ in objects]
    x0, y0, w, d = bed
    used = sorted({o.plate for o in objects})
    across = int(np.ceil(np.sqrt(len(used))))
    for number, plate in enumerate(used):
        px, py = number % across * w * PLATE_GAP, -(number // across) * d * PLATE_GAP
        idx = [i for i, o in enumerate(objects) if o.plate == plate]
        cols = int(np.ceil(np.sqrt(len(idx))))
        rows = int(np.ceil(len(idx) / cols))
        big = max(max(objects[i].size[:2]) for i in idx)
        cw, cd = (30.0, 30.0) if big <= 20 else (w / cols, d / rows)
        for k, i in enumerate(idx):
            c, r = k % cols, k // cols
            out[i] = np.array([x0 + w / 2 + cw * (c - (cols - 1) / 2) + px,
                               y0 + d / 2 + cd * (r - (rows - 1) / 2) + py, objects[i].size[2] / 2])
    return out


def _mesh_xml(o: PrintObject) -> str:
    vs = "\n".join('<vertex x="%.6g" y="%.6g" z="%.6g"/>' % tuple(p) for p in o.vertices.tolist())
    ts = "\n".join('<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(t) for t in o.triangles.tolist())
    return f"<mesh>\n<vertices>\n{vs}\n</vertices>\n<triangles>\n{ts}\n</triangles>\n</mesh>"


def _matrix(p) -> str:
    return "1 0 0 0 1 0 0 0 1 %.6f %.6f %.6f" % tuple(p)


def _rels(targets: Sequence[str]) -> str:
    body = "\n".join(f'<Relationship Target="{t}" Id="rel-{i}" Type="{REL_MODEL}"/>' for i, t in enumerate(targets, 1))
    return f'{XML}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n{body}\n</Relationships>\n'


CONTENT_TYPES = (XML + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
                 '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
                 '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
                 '<Default Extension="config" ContentType="text/xml"/>\n</Types>\n')


def write_3mf(path: Path | str, objects: Sequence[PrintObject], profile: PrintProfile) -> None:
    files = _universal(objects) if profile.universal else _project(objects, profile)
    with open(Path(path), "wb") as f, zipfile.ZipFile(f, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr("[Content_Types].xml", CONTENT_TYPES)
        z.writestr("_rels/.rels", _rels(["/3D/3dmodel.model"]))
        for name, text in files:
            z.writestr(name, text)


def _universal(objects):
    """3MF Core: столов в стандарте нет, поэтому детали стоят рядом, слайсер разложит их сам."""
    res, items, x = [], [], 0.0
    for i, o in enumerate(objects, 1):
        w, _, h = o.size
        res.append(f'<object id="{i}" type="model" name={quoteattr(f"{o.name} ({o.material})")}>\n{_mesh_xml(o)}\n</object>')
        items.append(f'<item objectid="{i}" transform="{_matrix((x + w / 2, o.size[1] / 2, h / 2))}"/>')
        x += w + 10.0
    return [("3D/3dmodel.model",
             f'{XML}<model unit="millimeter" xml:lang="ru" xmlns="{CORE}">\n<metadata name="Application">Kiborto</metadata>\n'
             "<resources>\n" + "\n".join(res) + "\n</resources>\n<build>\n" + "\n".join(items) + "\n</build>\n</model>\n")]


def _project(objects, profile: PrintProfile):
    """Проект OrcaSlicer / Bambu Studio с настройками из профиля."""
    ns = (f'xml:lang="en-US" xmlns="{CORE}" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
          f'xmlns:p="{PROD}" requiredextensions="p"')
    head = f'{XML}<model unit="millimeter" {ns}>\n'
    pos = _positions(objects, profile.bed())
    files, res, items, conf, plates, assemble, targets = [], [], [], [], {}, [], []
    for i, (o, p) in enumerate(zip(objects, pos)):
        part, obj = 2 * i + 1, 2 * i + 2
        inner = f"/3D/Objects/object_{i + 1}.model"
        targets.append(inner)
        files.append((inner[1:], f'{head}<metadata name="BambuStudio:3mfVersion">1</metadata>\n<resources>\n'
                      f'<object id="{part}" p:UUID="{uuid.uuid4()}" type="model">\n{_mesh_xml(o)}\n</object>\n'
                      "</resources>\n<build/>\n</model>\n"))
        res.append(f'<object id="{obj}" p:UUID="{uuid.uuid4()}" type="model">\n<components>\n'
                   f'<component p:path="{inner}" objectid="{part}" p:UUID="{uuid.uuid4()}" transform="{_matrix((0, 0, 0))}"/>\n'
                   "</components>\n</object>")
        items.append(f'<item objectid="{obj}" p:UUID="{uuid.uuid4()}" transform="{_matrix(p)}" printable="1" auto_drop="1"/>')
        name = quoteattr(o.name)
        conf.append(f'<object id="{obj}">\n<metadata key="name" value={name}/>\n'
                    f'<metadata key="extruder" value="{profile.extruder(o.material) or 1}"/>\n'
                    f'<part id="{part}" subtype="normal_part">\n<metadata key="name" value={name}/>\n'
                    '<metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n'
                    '<mesh_stat edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n'
                    "</part>\n</object>")
        plates.setdefault(o.plate, []).append(
            f'<model_instance>\n<metadata key="object_id" value="{obj}"/>\n<metadata key="instance_id" value="0"/>\n'
            f'<metadata key="identify_id" value="{100 + i}"/>\n</model_instance>')
        assemble.append(f'<assemble_item object_id="{obj}" instance_id="0" transform="{_matrix((0, 0, o.size[2] / 2))}" offset="0 0 0"/>')
    for n, plate in enumerate(sorted(plates), 1):
        conf.append(f'<plate>\n<metadata key="plater_id" value="{n}"/>\n<metadata key="plater_name" value=""/>\n'
                    '<metadata key="locked" value="false"/>\n' + "\n".join(plates[plate]) + "\n</plate>")
    meta = f'<metadata name="Application">{profile.application or "BambuStudio-02.00.00.00"}</metadata>\n'
    if profile.orca_version:
        meta += f'<metadata name="OrcaSlicer">{profile.orca_version}</metadata>\n'
    meta += '<metadata name="BambuStudio:3mfVersion">1</metadata>\n'
    files += [
        ("3D/3dmodel.model", head + meta + "<resources>\n" + "\n".join(res) + "\n</resources>\n"
         f'<build p:UUID="{uuid.uuid4()}">\n' + "\n".join(items) + "\n</build>\n</model>\n"),
        ("3D/_rels/3dmodel.model.rels", _rels(targets)),
        (SETTINGS_FILE, json.dumps(profile.settings, ensure_ascii=False, indent=4)),
        ("Metadata/model_settings.config", XML + "<config>\n" + "\n".join(conf) + "\n<assemble>\n"
         + "\n".join(assemble) + "\n</assemble>\n</config>\n"),
    ]
    return files
