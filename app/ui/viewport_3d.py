# -*- coding: utf-8 -*-
"""
3D-вьюпорт на базе PyVistaQt.
Отображает меш гильзы с вращением, зумом, орбитой.
"""
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel
from PySide6.QtCore import Qt
import pyvista as pv

try:
    from pyvistaqt import QtInteractor
    HAS_PYVISTAQT = True
except ImportError:
    HAS_PYVISTAQT = False

from app.models.params import GilzaParams
from app.core.gilza_builder import build_pyvista_mesh


class Viewport3D(QWidget):
    """
    Встроенный 3D-вьюпорт для отображения гильзы.
    Поддерживает орбитальное вращение и зум.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self._mesh_actor = None
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        if not HAS_PYVISTAQT:
            lbl = QLabel("⚠️ pyvistaqt не установлен.\nЗапустите: pip install pyvistaqt")
            lbl.setAlignment(Qt.AlignCenter)
            layout.addWidget(lbl)
            self._plotter = None
            return

        # Создаём PyVista plotter встроенный в Qt
        self._plotter = QtInteractor(self)
        self._plotter.set_background("#1e1e2e")

        # Настройка камеры
        self._plotter.camera.position = (500, -800, 400)
        self._plotter.camera.focal_point = (0, 0, 150)
        self._plotter.camera.up = (0, 0, 1)

        # Оси координат
        self._plotter.add_axes(interactive=False)

        layout.addWidget(self._plotter.interactor)

    def update_mesh(self, params: GilzaParams):
        """Обновляет меш в вьюпорте по новым параметрам."""
        if self._plotter is None:
            return

        # Удаляем старый меш
        if self._mesh_actor is not None:
            self._plotter.remove_actor(self._mesh_actor)
            self._mesh_actor = None

        # Строим новый
        mesh = build_pyvista_mesh(params)
        if mesh.n_points == 0:
            self._plotter.render()
            return

        self._mesh_actor = self._plotter.add_mesh(
            mesh,
            color="#C0A060",         # Телесный/кожаный цвет
            smooth_shading=True,
            show_edges=False,
            lighting=True,
            specular=0.3,
            ambient=0.2,
            diffuse=0.8,
        )

        # Сетка для ориентации
        self._plotter.render()

    def reset_camera(self):
        """Сбрасывает камеру к виду по умолчанию."""
        if self._plotter:
            self._plotter.reset_camera()
