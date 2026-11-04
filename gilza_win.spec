# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec для Windows .exe
Запускать: pyinstaller gilza_win.spec
"""

block_cipher = None

a = Analysis(
    ['main.py'],
    pathex=['.'],
    binaries=[],
    datas=[],
    hiddenimports=[
        'PySide6.QtCore',
        'PySide6.QtGui',
        'PySide6.QtWidgets',
        'PySide6.QtOpenGL',
        'PySide6.QtOpenGLWidgets',
        'pyvista',
        'pyvistaqt',
        'vtkmodules',
        'vtkmodules.all',
        'vtkmodules.util',
        'vtkmodules.util.numpy_support',
        'vtkmodules.qt.QVTKRenderWindowInteractor',
        'numpy',
        'numpy.lib.format',
        'scipy',
        'scipy.spatial',
        'scipy.interpolate',
        'stl',
        'stl.mesh',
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
    runtime_hooks=[],
    excludes=['tkinter', 'matplotlib.tests', 'numpy.tests'],
    cipher=block_cipher,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='Gilza',
    debug=False,
    strip=False,
    upx=False,
    console=False,  # Без чёрного окна консоли
    # icon='assets/icon.ico',  # Раскомментируй если добавишь иконку
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    name='Gilza',
)
