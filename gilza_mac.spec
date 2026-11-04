# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec-файл для сборки macOS .app бандла.
Запускать на macOS: pyinstaller gilza_mac.spec
"""

import sys
from pathlib import Path

block_cipher = None

a = Analysis(
    ['main.py'],
    pathex=['.'],
    binaries=[],
    datas=[],
    hiddenimports=[
        # PySide6
        'PySide6.QtCore',
        'PySide6.QtGui',
        'PySide6.QtWidgets',
        'PySide6.QtOpenGL',
        'PySide6.QtOpenGLWidgets',
        # PyVista / VTK
        'pyvista',
        'pyvistaqt',
        'vtkmodules',
        'vtkmodules.all',
        'vtkmodules.util',
        'vtkmodules.util.numpy_support',
        'vtkmodules.qt.QVTKRenderWindowInteractor',
        # NumPy / SciPy
        'numpy',
        'numpy.lib.format',
        'scipy',
        'scipy.spatial',
        'scipy.interpolate',
        # STL
        'stl',
        'stl.mesh',
        # App modules
        'app',
        'app.models',
        'app.models.params',
        'app.core',
        'app.core.gilza_builder',
        'app.core.exporter',
        'app.ui',
        'app.ui.main_window',
        'app.ui.params_panel',
        'app.ui.viewport_3d',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'tkinter',
        'matplotlib.tests',
        'numpy.tests',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='Gilza',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,  # Без консоли
    # icon='assets/icon.icns',  # Раскомментируй если добавишь иконку .icns
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch='arm64',  # Apple Silicon: M1 / M2 / M3 / M4
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='Gilza',
)

# macOS .app bundle
app = BUNDLE(
    coll,
    name='Gilza.app',
    # icon='assets/icon.icns',  # Раскомментируй если добавишь иконку .icns
    bundle_identifier='com.gilza.generator',
    info_plist={
        'CFBundleName': 'Генератор гильзы',
        'CFBundleDisplayName': 'Генератор гильзы',
        'CFBundleVersion': '1.0.0',
        'CFBundleShortVersionString': '1.0.0',
        'NSHighResolutionCapable': True,
        'NSRequiresAquaSystemAppearance': False,  # Поддержка Dark Mode
        'LSMinimumSystemVersion': '12.0',          # macOS Monterey+
    },
)
