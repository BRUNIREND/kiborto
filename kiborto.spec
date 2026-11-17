# -*- mode: python ; coding: utf-8 -*-
# Сборка: pyinstaller kiborto.spec  (Windows и macOS)
# Модуль bpy (Blender) включается автоматически, если установлен в окружение сборки.
import sys
from PyInstaller.utils.hooks import collect_all

datas = [("app/config/params.json", "app/config"), ("app/engine/worker.py", "app/engine"), ("assets", "assets")]
binaries, hiddenimports = [], ["pyvistaqt", "vtkmodules.all", "vtkmodules.qt.QVTKRenderWindowInteractor"]

for pkg in ("pyvista", "pyvistaqt", "vtkmodules"):
    d, b, h = collect_all(pkg)
    datas += d; binaries += b; hiddenimports += h

try:
    import bpy  # noqa: F401
    d, b, h = collect_all("bpy")
    datas += d; binaries += b; hiddenimports += h
except ImportError:
    print("ВНИМАНИЕ: bpy не установлен — сборка будет искать Blender 5.x на компьютере пользователя")

a = Analysis(["main.py"], pathex=["."], binaries=binaries, datas=datas, hiddenimports=hiddenimports,
             excludes=["tkinter", "matplotlib", "PyQt5", "PyQt6"], noarchive=False)
pyz = PYZ(a.pure)
icon = "assets/ui/app.ico" if sys.platform == "win32" else "assets/ui/app.icns"
import os
icon = icon if os.path.exists(icon) else None

exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="Kiborto", console=False, icon=icon,
          upx=False, argv_emulation=False)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="Kiborto")

if sys.platform == "darwin":
    app = BUNDLE(coll, name="Kiborto.app", icon=icon, bundle_identifier="ru.kiborto.shell",
                 info_plist={"NSHighResolutionCapable": True, "LSMinimumSystemVersion": "11.0"})
