# -*- mode: python ; coding: utf-8 -*-
# Сборка Kiborto (Windows x64 / macOS arm64):  pyinstaller scripts/build/kiborto.spec
# (обычно через build_win.bat / build_mac.sh рядом)
#
# В папке сборки два исполняемых файла:
#   Kiborto(.exe)        — приложение (оконное)
#   KibortoEngine(.exe)  — модуль расчёта формы (консольный, запускается скрыто)
# Blender (модуль bpy) входит в сборку, если установлен в окружение сборки.
import os
import sys
from PyInstaller.utils.hooks import collect_all

# Все пути ниже — от корня репозитория
ROOT = os.path.abspath(os.path.join(SPECPATH, "..", ".."))
os.chdir(ROOT)

block_cipher = None
_r = lambda *p: os.path.join(ROOT, *p)   # PyInstaller считает относительные пути от папки .spec
datas = [
    (_r("app/config/params.json"), "app/config"),
    (_r("app/config/assembly.json"), "app/config"),
    (_r("app/config/print_profiles"), "app/config/print_profiles"),
    (_r("assets"), "assets"),
    # Файлы для режима «установленный Blender»: его Python не видит архив PyInstaller
    (_r("app/__init__.py"), "app"),
    (_r("app/engine/__init__.py"), "app/engine"),
    (_r("app/engine/protocol.py"), "app/engine"),
    (_r("app/engine/worker.py"), "app/engine"),
]
binaries = []
hiddenimports = ["pyvistaqt", "vtkmodules.all", "vtkmodules.qt.QVTKRenderWindowInteractor",
                 "app.engine.worker", "app.engine.fake_worker", "app.devtools.screenshot_tour"]

for pkg in ("pyvista", "pyvistaqt", "vtkmodules"):
    d, b, h = collect_all(pkg)
    datas += d; binaries += b; hiddenimports += h

# Скрипты Blender (bpy/5.x/scripts) лежат обычными .py-файлами и импортируют стандартную
# библиотеку, которую PyInstaller по нашему коду не увидит — кладём её целиком (кроме лишнего).
from PyInstaller.utils.hooks import collect_submodules
_skip = {"tkinter", "turtle", "turtledemo", "idlelib", "test", "lib2to3", "ensurepip", "venv",
         "msilib", "pydoc_data", "this", "antigravity", "__phello__", "_tkinter"}
hiddenimports += [m for m in sorted(sys.stdlib_module_names) if m not in _skip and not m.startswith("_")]
for pkg in ("xml", "email", "http", "urllib", "json", "concurrent", "importlib", "ctypes",
            "sqlite3", "logging", "multiprocessing", "asyncio", "encodings", "html", "zoneinfo",
            "unittest", "xmlrpc", "wsgiref", "dbm", "curses" if sys.platform != "win32" else "json"):
    try:
        hiddenimports += collect_submodules(pkg)
    except Exception:
        pass

import glob
import importlib.util
_bpy_spec = importlib.util.find_spec("bpy")      # без import: он запускает весь Blender
if _bpy_spec is not None and _bpy_spec.origin:
    d, b, h = collect_all("bpy")
    datas += d; binaries += b; hiddenimports += h
    # Пакет bpy — это бинарник bpy/__init__.pyd (.so на macOS): PyInstaller сам его не берёт
    _bpy_dir = os.path.dirname(_bpy_spec.origin)
    for f in glob.glob(os.path.join(_bpy_dir, "__init__*.pyd")) + glob.glob(os.path.join(_bpy_dir, "__init__*.so")):
        binaries.append((f, "bpy"))
    print(f"bpy: включён в сборку ({_bpy_spec.origin})")
else:
    print("ВНИМАНИЕ: bpy не установлен — программе понадобится установленный Blender 5.x")

a = Analysis([_r("main.py")], pathex=[ROOT], binaries=binaries, datas=datas, hiddenimports=hiddenimports,
             excludes=["tkinter", "PyQt5", "PyQt6", "IPython", "pytest", "test", "idlelib"], noarchive=False)
pyz = PYZ(a.pure)

if sys.platform == "win32":
    icon = _r("assets/ui/app.ico")
elif sys.platform == "darwin":
    icon = _r("assets/ui/app.icns")
else:
    icon = None
icon = icon if icon and os.path.exists(icon) else None

app_exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="Kiborto", console=False, icon=icon,
              upx=False, argv_emulation=False, target_arch=None)
engine_exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="KibortoEngine", console=True, icon=icon,
                 upx=False, argv_emulation=False, target_arch=None)
coll = COLLECT(app_exe, engine_exe, a.binaries, a.datas, strip=False, upx=False, name="Kiborto")

if sys.platform == "darwin":
    app = BUNDLE(coll, name="Kiborto.app", icon=icon, bundle_identifier="ru.kiborto.shell",
                 info_plist={"CFBundleName": "Kiborto", "CFBundleDisplayName": "Kiborto",
                             "CFBundleShortVersionString": "0.2.0", "NSHighResolutionCapable": True,
                             "LSMinimumSystemVersion": "12.0",
                             # PyInstaller ставит LSBackgroundOnly=True, если в сборке есть EXE с console=True
                             # (у нас это KibortoEngine). Тогда macOS считает программу фоновой: нет значка
                             # в Dock, окно не становится активным и не получает клавиатуру. Явно выключаем.
                             "LSBackgroundOnly": False,
                             "LSUIElement": False,
                             "CFBundleExecutable": "Kiborto",
                             "NSPrincipalClass": "NSApplication"})
