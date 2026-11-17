# -*- coding: utf-8 -*-
"""Протокол обмена с геометрическим воркером.

Воркер сначала пишет в stdout строку READY_MARKER (до неё Blender может
печатать свой баннер), затем всё общение идёт кадрами:

    [4 байта тип][4 байта длина, little-endian][payload]

Типы кадров:
    HELO  воркер → клиент  JSON: версия Blender, имя движка
    BULD  клиент → воркер  JSON: {"seq", "inputs", "quality"}
    MESH  воркер → клиент  бинарно: заголовок JSON + вершины float32 + треугольники int32
    FAIL  воркер → клиент  JSON: {"seq", "message", "details"}
    QUIT  клиент → воркер  пусто

Модуль не зависит ни от Qt, ни от bpy: его импортирует и приложение, и воркер.
"""
from __future__ import annotations

import json
import struct
from typing import BinaryIO, Optional, Tuple

import numpy as np

READY_MARKER = b"@@KIBORTO-ENGINE-READY@@\n"
_HEAD = struct.Struct("<4sI")

HELO, BULD, MESH, FAIL, QUIT = b"HELO", b"BULD", b"MESH", b"FAIL", b"QUIT"


class ProtocolError(RuntimeError):
    pass


def write_frame(stream: BinaryIO, kind: bytes, payload: bytes = b"") -> None:
    stream.write(_HEAD.pack(kind, len(payload)))
    if payload:
        stream.write(payload)
    stream.flush()


def write_json(stream: BinaryIO, kind: bytes, obj: dict) -> None:
    write_frame(stream, kind, json.dumps(obj, ensure_ascii=False).encode("utf-8"))


def _read_exact(stream: BinaryIO, n: int) -> bytes:
    chunks = []
    while n > 0:
        chunk = stream.read(n)
        if not chunk:
            raise EOFError("Поток воркера закрыт")
        chunks.append(chunk)
        n -= len(chunk)
    return b"".join(chunks)


def read_frame(stream: BinaryIO) -> Tuple[bytes, bytes]:
    kind, length = _HEAD.unpack(_read_exact(stream, _HEAD.size))
    if length > 1 << 31:
        raise ProtocolError(f"Слишком большой кадр: {length}")
    return kind, _read_exact(stream, length) if length else b""


def wait_ready(stream: BinaryIO, log=None, limit: int = 1 << 22) -> None:
    """Пропускает всё, что Blender напечатал до маркера готовности."""
    seen = 0
    while True:
        line = stream.readline()
        if not line:
            raise EOFError("Воркер завершился до готовности")
        seen += len(line)
        if line.endswith(READY_MARKER):
            return
        if log is not None:
            log(line.decode("utf-8", "replace").rstrip())
        if seen > limit:
            raise ProtocolError("Не найден маркер готовности воркера")


# ── меш ──────────────────────────────────────────────────────────────
def pack_mesh(seq: int, vertices: np.ndarray, triangles: np.ndarray, meta: Optional[dict] = None) -> bytes:
    v = np.ascontiguousarray(vertices, dtype="<f4").reshape(-1, 3)
    t = np.ascontiguousarray(triangles, dtype="<i4").reshape(-1, 3)
    head = dict(meta or {})
    head.update(seq=seq, n_vertices=len(v), n_triangles=len(t))
    hb = json.dumps(head, ensure_ascii=False).encode("utf-8")
    return struct.pack("<I", len(hb)) + hb + v.tobytes() + t.tobytes()


def unpack_mesh(payload: bytes) -> Tuple[dict, np.ndarray, np.ndarray]:
    (hlen,) = struct.unpack_from("<I", payload, 0)
    head = json.loads(payload[4:4 + hlen].decode("utf-8"))
    off = 4 + hlen
    nv, nt = head["n_vertices"], head["n_triangles"]
    v = np.frombuffer(payload, dtype="<f4", count=nv * 3, offset=off).reshape(nv, 3)
    off += nv * 12
    t = np.frombuffer(payload, dtype="<i4", count=nt * 3, offset=off).reshape(nt, 3)
    return head, v, t
