# -*- coding: utf-8 -*-
import os
import sys
import threading
import time
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.core.params import ParamCatalog, fmt
from app.core.session import ProjectSession
from app.core.repository import ProjectRepository
from app.core.mesh_io import write_stl
from app.engine import protocol as P


@pytest.fixture
def cat():
    return ParamCatalog.load()


def test_catalog_loads(cat):
    assert [p.id for p in cat.basic()] == ["girth_1", "girth_2", "girth_3", "girth_4", "leg_height",
                                           "shaft_length", "shaft_diameter"]
    assert [p.id for p in cat.advanced()] == ["offset_bottom", "offset_top", "cutout_depth", "cutout_angle",
                                              "mount_height"]
    assert cat.defaults()["girth_3"] == 464


def test_parse_and_check(cat):
    assert cat.parse("350,5") == 350.5
    assert cat.parse(" 1 200 ") == 1200
    assert cat.parse("abc") is None
    assert cat.check_value("girth_1", "")[1] == "Введите значение"
    assert "число" in cat.check_value("girth_1", "x")[1]
    assert "Допустимо" in cat.check_value("girth_1", "5")[1]
    assert cat.check_value("girth_1", "350") == (350.0, None)
    assert fmt(360.0) == "360" and fmt(12.5) == "12,5"


def test_engine_inputs(cat):
    inputs = cat.engine_inputs(cat.defaults())
    assert inputs["Socket_3"] == pytest.approx(0.243)       # мм → метры, как в .blend моделлера
    assert inputs["Socket_2"] == pytest.approx(0.45)
    assert inputs["Socket_23"] == pytest.approx(250)        # «Длина штанги, мм» — как есть
    assert inputs["mount:Socket_1"] == pytest.approx(36.8)  # Ø штанги 33 + вкладыши → внутренний Ø кольца
    assert inputs["mount:Socket_6"] == pytest.approx(65)
    assert inputs["node:Математика.118/1"] == 75 and inputs["node:Математика.119/1"] == 107
    assert inputs["Socket_20"] == pytest.approx(0.08) and inputs["Socket_21"] == pytest.approx(149)
    assert inputs["Socket_19"] == 100 and inputs["Socket_9"] == pytest.approx(0.84)


def test_fit_check_and_text():
    from app.engine.fake_worker import build_demo, build_mount
    from app.engine.worker import fit_check
    from app.core.fit import describe
    cat = ParamCatalog.load()
    cfg = {"shaft_axis_mm": [-8.8, 0.0], "gap_mm": 1.0}
    ok_in = cat.engine_inputs(cat.defaults())
    v, f = build_demo(ok_in)
    mv, _ = build_mount(ok_in)
    assert fit_check(np, v.astype(float), mv.astype(float), cfg, 0.45, f)["ok"]
    assert describe({"ok": True}) == ""
    tight = cat.engine_inputs(dict(cat.defaults(), girth_1=150, girth_2=200))
    v, f = build_demo(tight)
    mv, _ = build_mount(tight)
    r = fit_check(np, v.astype(float), mv.astype(float), cfg, 0.45, f)
    assert not r["ok"] and r["lack_mm"] > 0 and r["min_girth_mm"] > r["girth_mm"]
    text = describe(r)
    assert "не помещается" in text and "между уровнями 0 и 0,42" in text
    short = cat.engine_inputs(dict(cat.defaults(), shaft_length=20, offset_bottom=10, offset_top=10, mount_height=150))
    v, f = build_demo(short)
    mv, _ = build_mount(short)
    assert "выходит за край" in describe(fit_check(np, v.astype(float), mv.astype(float), cfg, 0.45, f))


def test_session_flow(cat):
    s = ProjectSession.new(cat, "Иванов Иван Иванович")
    assert s.unconfirmed() == cat.ids() and not s.dirty
    assert s.set_text("girth_1", "370") is True
    assert s.states["girth_1"].confirmed and s.dirty
    # некорректное значение — модель не меняется, ошибка у поля
    before = dict(s.values)
    assert s.set_text("girth_2", "") is False
    assert s.states["girth_2"].error == "Введите значение"
    assert s.values == before
    # дополнительный параметр: высота крепления в пределах модели крепления (55–165 мм)
    s.set_text("girth_2", "330")
    assert s.set_text("mount_height", "600") is False
    assert "от 55 до 165" in s.states["mount_height"].error
    assert s.set_text("mount_height", "120") is True
    assert s.states["mount_height"].error is None
    assert s.values["mount_height"] == 120


def test_repository_roundtrip(tmp_path, cat):
    repo = ProjectRepository(tmp_path / "p.db")
    s = ProjectSession.new(cat, "Петров Алексей")
    pid = repo.create(s.patient_name, "левая голень", s.snapshot())
    s.mark_saved(pid)
    s.set_text("girth_3", "290")
    repo.save(pid, s.patient_name, s.notes, s.snapshot())
    time.sleep(1.1)
    pid2 = repo.create("Смирнова Анна", "", ProjectSession.new(cat, "x").snapshot())
    recs = repo.list()
    assert [r.id for r in recs] == [pid2, pid]           # новые сверху
    assert [r.id for r in repo.list("смирн")] == [pid2]  # поиск без учёта регистра
    rec = repo.get(pid)
    restored = ProjectSession.restore(cat, pid, rec.patient_name, rec.notes, rec.created_at, repo.values(pid))
    assert restored.values["girth_3"] == 290
    assert restored.states["girth_3"].confirmed and not restored.states["girth_1"].confirmed
    assert not restored.dirty
    repo.close()


def test_stl(tmp_path):
    v = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]], dtype=np.float32)
    t = np.array([[0, 1, 2]])
    path = tmp_path / "кириллица.stl"
    write_stl(path, v, t, scale=10)
    data = path.read_bytes()
    assert len(data) == 80 + 4 + 50
    assert int.from_bytes(data[80:84], "little") == 1


def test_protocol_roundtrip():
    import io
    buf = io.BytesIO()
    v = np.random.rand(10, 3).astype(np.float32)
    t = np.random.randint(0, 10, (7, 3)).astype(np.int32)
    buf.write(b"Blender 5.2 noise\n\n" + P.READY_MARKER)
    P.write_frame(buf, P.MESH, P.pack_mesh(5, v, t, {"elapsed_ms": 1}))
    buf.seek(0)
    P.wait_ready(buf)
    kind, payload = P.read_frame(buf)
    head, v2, t2 = P.unpack_mesh(payload)
    assert kind == P.MESH and head["seq"] == 5
    assert np.array_equal(v, v2) and np.array_equal(t, t2)


def test_demo_engine_latest_wins(cat, monkeypatch):
    monkeypatch.setenv("KIBORTO_ENGINE", "demo")
    monkeypatch.setenv("KIBORTO_DEMO_DELAY", "0.3")
    from app.engine.locate import locate
    from app.engine.client import GeometryEngine
    events = []
    done = threading.Event()

    def on_event(kind, data):
        events.append((kind, data))
        seen = {(d["tag"], d["seq"]) for k, d in events if k == "mesh"}
        if ("export", 6) in seen and ("view", 5) in seen:
            done.set()

    eng = GeometryEngine(locate(), on_event)
    eng.start()
    base = cat.engine_inputs(cat.defaults())
    for i in range(5):            # 5 быстрых правок подряд
        eng.request_view(dict(base, Socket_4=base["Socket_4"] + i))
    eng.request_export(base)
    assert done.wait(20), events
    eng.stop()
    meshes = [d for k, d in events if k == "mesh"]
    view_seqs = [d["seq"] for d in meshes if d["tag"] == "view"]
    assert len(view_seqs) <= 2 and view_seqs[-1] == 5   # промежуточные отброшены
    assert meshes[-1]["vertices"].shape[1] == 3
    assert any(k == "ready" for k, _ in events)


def test_worker_with_fake_bpy(cat, tmp_path):
    """worker.py по протоколу: HELO, расчёт, неизвестный вход → предупреждение."""
    import json, subprocess
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(ROOT / "tests" / "fake_bpy"), str(ROOT)]))
    proc = subprocess.Popen([sys.executable, "-m", "app.engine.worker", "--config",
                             str(ROOT / "app" / "config" / "params.json"), "--root", str(ROOT)],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=ROOT, env=env)
    P.wait_ready(proc.stdout)
    kind, payload = P.read_frame(proc.stdout)
    assert kind == P.HELO, payload
    info = json.loads(payload)
    assert info["engine"] == "blender" and info["inputs"]["Socket_3"].startswith("Обхват")
    inputs = cat.engine_inputs(cat.defaults())
    inputs["Socket_999"] = 1
    P.write_json(proc.stdin, P.BULD, {"seq": 7, "inputs": inputs, "quality": "preview"})
    kind, payload = P.read_frame(proc.stdout)
    assert kind == P.MESH, payload[:300]
    head, v, t = P.unpack_mesh(payload)
    assert head["seq"] == 7 and t.shape == (3, 3)                # оболочка + 2 детали крепления
    assert head["parts"]["shell_tris"] == 1 and "fit" in head
    assert v[1, 0] == pytest.approx(inputs["Socket_4"])          # вход дошёл до модели
    assert any("Socket_999" in w for w in head["warnings"])
    # финальное качество: в новой модели переопределений нет
    P.write_json(proc.stdin, P.BULD, {"seq": 8, "inputs": inputs, "quality": "final"})
    kind, payload = P.read_frame(proc.stdout)
    head, _, _ = P.unpack_mesh(payload)
    assert head["quality"] == "final" and not any("Узел" in w for w in head["warnings"])
    P.write_frame(proc.stdin, P.QUIT)
    assert proc.wait(5) == 0
