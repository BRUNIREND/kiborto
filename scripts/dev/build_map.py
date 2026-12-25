"""Карта проекта: модули, связи, потоки.

Запуск из корня репозитория:  python scripts/dev/build_map.py
Нужен только стандартный Python, без интернета и без сторонних сервисов.

Пишет в docs/map/:
  CODEMAP.md       — компактная текстовая карта: что где лежит, классы и функции
                     с номерами строк, кто кого импортирует. Её читает Claude
                     в начале работы вместо поиска по всему коду.
  graph.html       — интерактивная карта (открыть в браузере).
  graph.json       — те же данные для других инструментов.
  GRAPH_REPORT.md  — короткий обзор: слои, главные узлы, потоки, подозрительные связи.

Импорты, классы и функции берутся из кода сами (AST). Описания модулей,
файлы и программы вне кода, связи при работе и потоки — из map_extras.json:
поменялась архитектура — поправь его, новые модули появятся и без этого.
"""
from __future__ import annotations

import ast
import collections
import datetime
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = ROOT / "docs" / "map"
SCAN = ["main.py", "app", "tests"]

# Слой не может импортировать слои правее себя в этом порядке — иначе это подозрительно.
LAYER_RANK = {"core": 0, "export": 1, "engine": 1, "ui": 2, "devtools": 3, "entry": 3, "tests": 4}


def modname(rel: Path) -> str:
    parts = list(rel.with_suffix("").parts)
    if parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def layer_of(mod: str) -> str:
    if mod.startswith("tests"):
        return "tests"
    parts = mod.split(".")
    if parts[0] == "app" and len(parts) > 2:
        return parts[1]
    if parts[0] == "app":
        return "core"  # app/paths.py и подобные общие утилиты
    return "entry"


def first_line(text: str | None) -> str:
    return (text or "").strip().split("\n")[0].strip()


def scan() -> tuple[dict, list]:
    files = []
    for item in SCAN:
        p = ROOT / item
        files += [p] if p.is_file() else sorted(p.rglob("*.py"))
    mods = {modname(f.relative_to(ROOT)): f for f in files}
    nodes, edges, seen = {}, [], set()
    for mod, path in mods.items():
        src = path.read_text(encoding="utf-8")
        tree = ast.parse(src)
        symbols = []
        for n in tree.body:
            if isinstance(n, ast.ClassDef):
                methods = [m.name for m in n.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))]
                symbols.append({"kind": "class", "name": n.name, "line": n.lineno,
                                "doc": first_line(ast.get_docstring(n)), "methods": methods})
            elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                symbols.append({"kind": "def", "name": n.name, "line": n.lineno,
                                "doc": first_line(ast.get_docstring(n))})
        nodes[mod] = {"id": mod, "file": path.relative_to(ROOT).as_posix(), "loc": len(src.splitlines()),
                      "doc": first_line(ast.get_docstring(tree)), "symbols": symbols, "package": not symbols and path.name == "__init__.py"}
        for n in ast.walk(tree):
            targets = []
            if isinstance(n, ast.ImportFrom):
                base = n.module or ""
                if n.level:
                    pkg = mod.split(".") if path.name == "__init__.py" else mod.split(".")[:-1]
                    pkg = pkg[: len(pkg) - (n.level - 1)]
                    base = ".".join(pkg + ([base] if base else []))
                targets = [f"{base}.{a.name}" if f"{base}.{a.name}" in mods else base for a in n.names]
            elif isinstance(n, ast.Import):
                targets = [a.name for a in n.names]
            for t in targets:
                while t and t not in mods and "." in t:
                    t = t.rsplit(".", 1)[0]
                if t in mods and t != mod and (mod, t) not in seen:
                    seen.add((mod, t))
                    edges.append({"source": mod, "target": t, "kind": "imports", "why": "импорт"})
    return nodes, edges


def git_head() -> tuple[str, str]:
    def run(*args):
        try:
            return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=10).stdout.strip()
        except OSError:
            return ""
    return run("rev-parse", "--short", "HEAD") or "?", run("rev-parse", "--abbrev-ref", "HEAD") or "?"


def build() -> dict:
    extras = json.loads((HERE / "map_extras.json").read_text(encoding="utf-8"))
    layers = dict(extras["layers"])
    code_nodes, edges = scan()
    nodes = []
    for m in code_nodes.values():
        if m["package"]:
            continue  # пустые __init__.py
        lay = layer_of(m["id"])
        layers.setdefault(lay, lay)
        nodes.append({"id": m["id"], "label": "main.py" if m["id"] == "main" else m["id"].split(".")[-1],
                      "file": m["file"], "layer": lay, "loc": m["loc"],
                      "desc": extras["describe"].get(m["id"]) or m["doc"] or "—",
                      "symbols": [s["name"] for s in m["symbols"] if not s["name"].startswith("_") or s["kind"] == "class"][:24],
                      "detail": m["symbols"]})
    for x in extras["nodes"]:
        nodes.append({"id": x["id"], "label": x["id"], "file": x["file"], "layer": x["layer"], "loc": 0,
                      "desc": x["desc"], "symbols": [], "detail": []})
    ids = {n["id"] for n in nodes}
    edges = [e for e in edges if e["source"] in ids and e["target"] in ids]
    missing = []
    for e in extras["edges"]:
        if e["source"] in ids and e["target"] in ids:
            edges.append(dict(e))
        else:
            missing.append(f"{e['source']} → {e['target']}")
    flows = []
    for f in extras["flows"]:
        steps = [s for s in f["steps"] if s["node"] in ids]
        missing += [f"поток «{f['name']}»: {s['node']}" for s in f["steps"] if s["node"] not in ids]
        flows.append({"id": f["id"], "name": f["name"], "steps": steps})
    deg = collections.Counter()
    for e in edges:
        deg[e["source"]] += 1
        deg[e["target"]] += 1
    for n in nodes:
        n["deg"] = deg[n["id"]]
    commit, branch = git_head()
    return {"meta": {"commit": commit, "branch": branch, "date": datetime.date.today().isoformat(), "missing": missing},
            "layers": layers, "nodes": nodes, "edges": edges, "flows": flows}


def short(mid: str) -> str:
    return "main.py" if mid == "main" else mid.removeprefix("app.")


def suspicious(g: dict) -> list[str]:
    by = {n["id"]: n for n in g["nodes"]}
    out = []
    for e in g["edges"]:
        if e["kind"] != "imports":
            continue
        a, b = by[e["source"]]["layer"], by[e["target"]]["layer"]
        if a in LAYER_RANK and b in LAYER_RANK and LAYER_RANK[b] > LAYER_RANK[a]:
            out.append(f"`{short(e['source'])}` ({g['layers'][a]}) импортирует `{short(e['target'])}` ({g['layers'][b]})")
        elif a == b == "engine" and e["source"].endswith("fake_worker") and e["target"].endswith(".worker"):
            out.append(f"`{short(e['source'])}` импортирует настоящий `{short(e['target'])}` — демо-режим тянет код Blender-воркера")
    return out


def codemap(g: dict) -> str:
    m = g["meta"]
    by = {n["id"]: n for n in g["nodes"]}
    out_e, in_e = collections.defaultdict(list), collections.defaultdict(list)
    for e in g["edges"]:
        out_e[e["source"]].append(e)
        in_e[e["target"]].append(e)
    code = [n for n in g["nodes"] if n["loc"]]
    L = [f"# CODEMAP — Kiborto",
         "",
         f"Сгенерировано `scripts/dev/build_map.py` — ветка `{m['branch']}`, коммит `{m['commit']}`, {m['date']}. "
         f"{len(code)} модулей, {sum(n['loc'] for n in code)} строк. Не править руками: поправь код или `scripts/dev/map_extras.json` и перезапусти.",
         "",
         "Окно (PySide6) и расчёт формы — разные процессы: `engine/client` запускает `engine/worker` (в сборке это тот же `main.py "
         "--geometry-worker`) и обменивается кадрами через stdin/stdout. Воркер открывает `assets/shell.blend` и отдаёт треугольники "
         "и результат проверки крепления. Поля врача, входы модели и проверка крепления описаны в `app/config/params.json`.",
         ""]
    for key, name in g["layers"].items():
        group = sorted((n for n in g["nodes"] if n["layer"] == key and n["loc"]), key=lambda n: n["file"])
        if not group:
            continue
        L += [f"## {name}", ""]
        for n in group:
            L.append(f"### `{n['file']}` — {n['loc']} стр.")
            L.append(n["desc"])
            for s in n["detail"]:
                if s["kind"] == "class":
                    meth = ", ".join(x for x in s["methods"] if not x.startswith("__") or x == "__init__")
                    L.append(f"- class `{s['name']}` :{s['line']}" + (f" — {s['doc']}" if s["doc"] else "") + (f"  \n  методы: {meth}" if meth else ""))
                else:
                    L.append(f"- `{s['name']}()` :{s['line']}" + (f" — {s['doc']}" if s["doc"] else ""))
            imp = [short(e["target"]) for e in out_e[n["id"]] if e["kind"] == "imports"]
            usedby = [short(e["source"]) for e in in_e[n["id"]] if e["kind"] == "imports"]
            run = [f"{'→' if e['source'] == n['id'] else '←'} {short(e['target'] if e['source'] == n['id'] else e['source'])} ({e['why']})"
                   for e in out_e[n["id"]] + in_e[n["id"]] if e["kind"] != "imports"]
            if imp:
                L.append(f"- импортирует: {', '.join(imp)}")
            if usedby:
                L.append(f"- импортируют: {', '.join(usedby)}")
            if run:
                L.append(f"- при работе/сборке: {'; '.join(run)}")
            L.append("")
    L += ["## Файлы, программы и сборка вне кода", ""]
    for n in (n for n in g["nodes"] if not n["loc"]):
        rel = [f"{'→' if e['source'] == n['id'] else '←'} {short(e['target'] if e['source'] == n['id'] else e['source'])}"
               for e in out_e[n["id"]] + in_e[n["id"]]]
        L.append(f"- **{n['label']}** (`{n['file']}`) — {n['desc']}" + (f" Связи: {', '.join(rel)}." if rel else ""))
    L += ["", "## Потоки", ""]
    for f in g["flows"]:
        L.append(f"**{f['name']}**")
        L += [f"{i}. `{short(s['node'])}` — {s['text']}" for i, s in enumerate(f["steps"], 1)]
        L.append("")
    sus = suspicious(g)
    if sus:
        L += ["## Связи против слоёв", ""] + [f"- {s}" for s in sus] + [""]
    if m["missing"]:
        L += ["## Устарело в map_extras.json", ""] + [f"- {s}" for s in m["missing"]] + [""]
    return "\n".join(L)


def report(g: dict) -> str:
    m = g["meta"]
    code = [n for n in g["nodes"] if n["loc"]]
    L = ["# Обзор карты проекта Kiborto", "",
         f"Ветка `{m['branch']}`, коммит `{m['commit']}`, {m['date']}. {len(code)} модулей Python, {sum(n['loc'] for n in code)} строк, "
         f"{len(g['nodes'])} узлов, {len(g['edges'])} связей. Подробно — `CODEMAP.md`, интерактивно — `graph.html`.", "",
         "## Слои", "", "| Слой | Узлов | Строк |", "|---|---|---|"]
    for k, v in g["layers"].items():
        grp = [n for n in g["nodes"] if n["layer"] == k]
        if grp:
            L.append(f"| {v} | {len(grp)} | {sum(n['loc'] for n in grp) or '—'} |")
    L += ["", "## Больше всего связей", "", "| Узел | Связей | Что это |", "|---|---|---|"]
    L += [f"| `{short(n['id'])}` | {n['deg']} | {n['desc']} |" for n in sorted(g["nodes"], key=lambda n: -n["deg"])[:8]]
    L += ["", "## Самые большие модули", ""]
    L += [f"- `{n['file']}` — {n['loc']} строк" for n in sorted(code, key=lambda n: -n["loc"])[:5]]
    L += ["", "## Потоки", ""]
    L += [f"- **{f['name']}:** " + " → ".join(f"`{short(s['node'])}`" for s in f["steps"]) for f in g["flows"]]
    sus = suspicious(g)
    if sus:
        L += ["", "## Связи против слоёв", ""] + [f"- {s}" for s in sus]
    if m["missing"]:
        L += ["", "## Устарело в map_extras.json", ""] + [f"- {s}" for s in m["missing"]]
    return "\n".join(L) + "\n"


def main() -> int:
    g = build()
    OUT.mkdir(parents=True, exist_ok=True)
    slim = {**g, "nodes": [{k: v for k, v in n.items() if k != "detail"} for n in g["nodes"]]}
    (OUT / "graph.json").write_text(json.dumps(slim, ensure_ascii=False, indent=1), encoding="utf-8")
    tpl = (HERE / "map_template.html").read_text(encoding="utf-8")
    (OUT / "graph.html").write_text(tpl.replace("__DATA__", json.dumps(slim, ensure_ascii=False)), encoding="utf-8")
    (OUT / "CODEMAP.md").write_text(codemap(g), encoding="utf-8")
    (OUT / "GRAPH_REPORT.md").write_text(report(g), encoding="utf-8")
    print(f"Карта готова: {OUT}  ({len(g['nodes'])} узлов, {len(g['edges'])} связей)")
    for s in g["meta"]["missing"]:
        print("  устарело в map_extras.json:", s)
    return 0


if __name__ == "__main__":
    sys.exit(main())
