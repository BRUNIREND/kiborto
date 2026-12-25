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
from app.engine import protocol as P


@pytest.fixture
def cat():
    return ParamCatalog.load()


def test_catalog_loads(cat):
    assert [p.id for p in cat.basic()] == ["girth_1", "girth_2", "girth_3", "girth_4", "leg_height",
                                           "shaft_length", "shaft_diameter"]
    assert [p.id for p in cat.advanced()] == ["offset_bottom", "offset_top", "cutout_depth", "cutout_angle",
                                              "mount_height"]
    assert cat.defaults()["girth_3"] == 370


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
    assert inputs["Socket_3"] == pytest.approx(0.23)      # мм → метры, как в .blend моделлера
    assert inputs["Socket_2"] == pytest.approx(0.32)
    assert inputs["Socket_23"] == pytest.approx(50)        # «Длина штанги, мм» — как есть
    assert inputs["mount:Socket_13"] == pytest.approx(33)   # Ø штанги — как есть, кольцо считает драйвер в .blend
    assert inputs["mount:Socket_6"] == pytest.approx(90)
    assert inputs["Socket_31"] == 80 and inputs["Socket_32"] == 90
    assert inputs["Socket_20"] == pytest.approx(0.06) and inputs["Socket_21"] == pytest.approx(120)
    assert inputs["Socket_19"] == 100 and inputs["Socket_9"] == pytest.approx(0.84)


def test_fit_check_and_text():
    from app.engine.fake_worker import build_demo, build_mount
    from app.engine.worker import fit_check
    from app.core.fit import describe
    cat = ParamCatalog.load()
    cfg = {"shaft_axis_mm": [-8.8, 0.0], "gap_mm": 1.0}
    base = dict(cat.defaults(), girth_1=243, mount_height=65)
    ok_in = cat.engine_inputs(base)
    v, f = build_demo(ok_in)
    mv, _ = build_mount(ok_in)
    assert fit_check(np, v.astype(float), mv.astype(float), cfg, 0.45, f)["ok"]
    assert describe({"ok": True}) == ""
    tight = cat.engine_inputs(dict(base, girth_1=150, girth_2=200))
    v, f = build_demo(tight)
    mv, _ = build_mount(tight)
    r = fit_check(np, v.astype(float), mv.astype(float), cfg, 0.45, f)
    assert not r["ok"] and r["lack_mm"] > 0 and r["min_girth_mm"] > r["girth_mm"]
    text = describe(r)
    assert "не помещается" in text and "между уровнями 0 % и 45 %" in text
    short = cat.engine_inputs(dict(base, shaft_length=20, offset_bottom=10, offset_top=10, mount_height=150))
    v, f = build_demo(short)
    mv, _ = build_mount(short)
    assert "выходит за край" in describe(fit_check(np, v.astype(float), mv.astype(float), cfg, 0.45, f))


def test_short_shell_rule(cat):
    s = ProjectSession.new(cat, "x")
    s.set_text("offset_bottom", "20")
    s.set_text("offset_top", "20")
    assert "слишком короткая" in s.states["shaft_length"].error
    s.set_text("shaft_length", "60")
    assert s.states["shaft_length"].error is None and not s.has_errors()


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


def test_close_small_holes():
    from app.export.threemf import close_small_holes, open_edges
    box = np.array([[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5],
                    [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]])
    assert len(open_edges(box)) == 0 and close_small_holes(box) is box
    fixed = close_small_holes(box[:-2])                    # нет одной грани
    assert len(open_edges(box[:-2])) == 4 and len(fixed) == 12 and len(open_edges(fixed)) == 0
    directed = {tuple(e) for f in fixed for e in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0]))}
    assert len(directed) == 36                             # нормаль заплатки смотрит туда же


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


# ── выгрузка 3MF ─────────────────────────────────────────────────────
def _demo_objects(cat, with_mount=True, **kw):
    from app.engine.fake_worker import MOUNT_PARTS, build_demo, build_mount
    from app.export.threemf import build_objects
    inputs = cat.engine_inputs(dict(cat.defaults(), **kw))
    v, f = build_demo(inputs)
    mv, mf = build_mount(inputs)
    meta = {"parts": {"shell_tris": len(f), "items": [[n, len(q)] for n, q in zip(MOUNT_PARTS, np.array_split(mf, len(MOUNT_PARTS)))]}}
    return build_objects(np.vstack([v, mv]), np.vstack([f, mf + len(v)]), meta, cat.engine.print_spec, 1000.0, with_mount)


def test_3mf_project(cat, tmp_path):
    """Проект OrcaSlicer: крепление на первом столе из PETG, оболочка на втором из TPU."""
    import json, zipfile
    import xml.etree.ElementTree as ET
    from app.export import print_profiles as pp
    from app.export.threemf import check_printer, write_3mf
    prof = next(p for p in pp.load_all() if p.id == "flashforge_ad5x")
    objs = _demo_objects(cat)
    assert [o.plate for o in objs] == [0, 0, 0, 0, 1, 2, 2, 2, 2] and check_printer(objs, prof) == []
    path = tmp_path / "файл печати.3mf"
    write_3mf(path, objs, prof)
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("3D/3dmodel.model"))
        items = root.findall(".//{*}build/{*}item")
        xs = [float(i.get("transform").split()[9]) for i in items]
        assert len(items) == 9 and max(xs[:4]) < 220 and 264 < xs[4] < 484      # второй стол
        ys = [float(i.get("transform").split()[10]) for i in items]
        assert all(-264 < y < -44 for y in ys[5:]) and max(xs[5:]) < 220             # третий — во втором ряду
        assert json.loads(z.read("Metadata/project_settings.config")) == prof.settings
        conf = ET.fromstring(z.read("Metadata/model_settings.config"))
        ext = [o.find("metadata[@key='extruder']").get("value") for o in conf.findall("object")]
        assert ext == ["1"] * 4 + ["2"] * 5                                   # PETG и TPU из профиля
        assert [len(p.findall("model_instance")) for p in conf.findall("plate")] == [4, 1, 4]
        ids = {o.get("id") for o in conf.findall("object")}
        assert ids == {i.get("objectid") for i in items}
        for c in root.iter("{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}component"):
            sub = ET.fromstring(z.read(c.get("{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}path")[1:]))
            assert sub.find(".//{*}object").get("id") == c.get("objectid")
    # длинная оболочка не влезает по высоте — предупреждаем
    long = _demo_objects(cat, with_mount=False, shaft_length=250)
    assert len(long) == 1 and long[0].plate == 0
    assert "выше области печати" in check_printer(long, prof)[0]


def test_3mf_universal(cat, tmp_path):
    import zipfile
    import xml.etree.ElementTree as ET
    from app.export.print_profiles import UNIVERSAL_PROFILE
    from app.export.threemf import check_printer, write_3mf
    objs = _demo_objects(cat)
    write_3mf(tmp_path / "u.3mf", objs, UNIVERSAL_PROFILE)
    with zipfile.ZipFile(tmp_path / "u.3mf") as z:
        assert not any(n.startswith("Metadata") for n in z.namelist())
        root = ET.fromstring(z.read("3D/3dmodel.model"))
    assert root.get("unit") == "millimeter" and len(root.findall(".//{*}object")) == 9
    assert len(root.findall(".//{*}triangle")) == sum(len(o.triangles) for o in objs)
    assert check_printer(objs, UNIVERSAL_PROFILE) == []


def test_print_profile_import(cat, tmp_path, monkeypatch):
    import zipfile
    from app.export import print_profiles as pp
    from app.export.threemf import write_3mf
    monkeypatch.setenv("KIBORTO_DATA_DIR", str(tmp_path / "data"))
    base = next(p for p in pp.load_all() if p.id == "flashforge_ad5x")
    mine = pp.PrintProfile("x", "x", dict(base.settings, printer_settings_id="Мой принтер 0.6",
                                          printable_height="300"), base.application, base.orca_version)
    write_3mf(tmp_path / "p.3mf", _demo_objects(cat), mine)
    added = pp.import_project(tmp_path / "p.3mf")
    assert added.user and added.height() == 300 and "Мой принтер" in added.title
    assert added.id in [p.id for p in pp.load_all()]
    with zipfile.ZipFile(tmp_path / "geo.3mf", "w") as z:
        z.writestr("3D/3dmodel.model", "<model/>")
    with pytest.raises(pp.ProfileError, match="нет настроек печати"):
        pp.import_project(tmp_path / "geo.3mf")
    (tmp_path / "bad.3mf").write_bytes(b"123")
    with pytest.raises(pp.ProfileError, match="не 3MF"):
        pp.import_project(tmp_path / "bad.3mf")


def test_hint_images_unique_and_simple(cat):
    """У каждого параметра свой рисунок, и в нём только то, что умеет QtSvg."""
    import xml.etree.ElementTree as ET
    from app.paths import resource
    seen = {}
    for p in cat.params:
        assert p.hint.image and p.hint.place and p.hint.how, p.id
        path = resource(p.hint.image)
        assert path.is_file(), p.id
        if path.suffix == ".svg":
            tags = {el.tag.split("}")[1] for el in ET.parse(path).iter()}
            assert tags <= {"svg", "title", "path", "rect", "circle", "text"}, (p.id, tags)
        body = path.read_bytes()
        assert body not in seen, f"{p.id} повторяет рисунок {seen[body]}"
        seen[body] = p.id


def test_hint_mark_needs_confirmed_height(cat):
    s = ProjectSession.new(cat, "Тест")
    assert s.hint_mark("girth_1") == ""
    assert "Сначала введите" in s.hint_mark("girth_2")      # 450 по умолчанию — не замер
    s.set_text("leg_height", "400")
    assert s.hint_mark("girth_2").startswith("180 мм")
    assert s.hint_mark("girth_3").startswith("300 мм")
    s.set_text("leg_height", "")
    assert "Сначала введите" in s.hint_mark("girth_2")


def test_shaft_up_to_35(cat):
    assert cat.check_value("shaft_diameter", "35") == (35.0, None)
    assert cat.check_value("shaft_diameter", "35,5")[1]
    # Blender обрезает значение по пределу входа — предел в модели должен быть не уже, чем у поля
    import json
    from types import SimpleNamespace as NS
    from app.engine.worker import BlenderShell
    cfg = json.loads((ROOT / "app/config/params.json").read_text(encoding="utf-8"))["engine"]
    p = cat.get("shaft_diameter")
    item = NS(identifier="Socket_13", min_value=25.0, max_value=34.0)
    group = NS(interface=NS(items_tree=[item]))
    BlenderShell._widen_limits(NS(cfg=cfg, mod=None, extra={"mount": NS(node_group=group)}))
    assert item.min_value <= p.min and item.max_value >= p.max


def test_assembly_loads(tmp_path):
    from app.core import assembly
    from app.paths import resource
    plan = assembly.load()
    assert len(plan.steps) == 6
    for step in plan.steps:
        assert step.text and step.images and all(resource(p.file).is_file() for p in step.images), step.title
    f = tmp_path / "a.json"
    f.write_text('{"subtitle": "x", "steps": [{"title": "Шаг", "text": "Текст"}]}', encoding="utf-8")
    assert assembly.load(f).steps[0].title == "Шаг"
    f.write_text("{", encoding="utf-8")
    assert assembly.load(f).steps == []          # испорченный файл не роняет программу


def test_builtin_profile_keeps_modeler_settings():
    from app.export import print_profiles
    p = next(x for x in print_profiles.load_all() if x.id == "flashforge_ad5x")
    assert p.settings["enable_support"] == "1" and p.settings["reduce_crossing_wall"] == "1"
    assert p.settings["brim_type"] == "no_brim"
    assert p.extruder("PETG") == 1 and p.extruder("TPU") == 2
