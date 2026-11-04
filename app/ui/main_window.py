# -*- coding: utf-8 -*-
"""
Главное окно приложения «Генератор гильзы».
"""
import os
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QPushButton, QStatusBar, QFileDialog, QMessageBox,
    QToolBar, QLabel, QSplitter
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QIcon, QFont, QAction

from app.models.params import GilzaParams
from app.ui.params_panel import ParamsPanel
from app.ui.viewport_3d import Viewport3D
from app.core.exporter import export_stl, export_obj


class MainWindow(QMainWindow):
    """Главное окно приложения."""

    def __init__(self):
        super().__init__()
        self._params = GilzaParams()
        self._update_timer = QTimer()
        self._update_timer.setSingleShot(True)
        self._update_timer.setInterval(300)  # 300 мс дебаунс
        self._update_timer.timeout.connect(self._do_update_mesh)

        self._setup_window()
        self._setup_toolbar()
        self._setup_central()
        self._setup_statusbar()

        # Первичное построение
        QTimer.singleShot(100, lambda: self._viewport.update_mesh(self._params))

    def _setup_window(self):
        self.setWindowTitle("Генератор гильзы")
        self.setMinimumSize(1100, 700)
        self.resize(1300, 800)

        # Dark style
        self.setStyleSheet("""
            QMainWindow, QWidget {
                background-color: #1e1e2e;
                color: #cdd6f4;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 13px;
            }
            QGroupBox {
                border: 1px solid #45475a;
                border-radius: 6px;
                margin-top: 6px;
                padding-top: 4px;
                font-weight: bold;
                color: #89b4fa;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 8px;
                padding: 0 4px;
            }
            QDoubleSpinBox, QSpinBox {
                background-color: #313244;
                border: 1px solid #45475a;
                border-radius: 4px;
                padding: 3px 6px;
                color: #cdd6f4;
            }
            QDoubleSpinBox:focus, QSpinBox:focus {
                border-color: #89b4fa;
            }
            QPushButton {
                background-color: #313244;
                border: 1px solid #45475a;
                border-radius: 6px;
                padding: 6px 16px;
                color: #cdd6f4;
            }
            QPushButton:hover {
                background-color: #45475a;
                border-color: #89b4fa;
            }
            QPushButton:pressed {
                background-color: #89b4fa;
                color: #1e1e2e;
            }
            QPushButton#btn_stl {
                background-color: #a6e3a1;
                color: #1e1e2e;
                font-weight: bold;
            }
            QPushButton#btn_stl:hover {
                background-color: #94e2d5;
            }
            QPushButton#btn_obj {
                background-color: #89b4fa;
                color: #1e1e2e;
                font-weight: bold;
            }
            QScrollArea {
                border: none;
                background-color: #181825;
            }
            QLabel {
                color: #cdd6f4;
            }
            QStatusBar {
                background-color: #181825;
                color: #6c7086;
            }
            QSplitter::handle {
                background-color: #45475a;
                width: 3px;
            }
            QToolBar {
                background-color: #181825;
                border-bottom: 1px solid #313244;
                spacing: 8px;
                padding: 4px;
            }
        """)

    def _setup_toolbar(self):
        toolbar = QToolBar("Инструменты")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        # Кнопка сброса камеры
        btn_reset = QPushButton("Сбросить камеру")
        btn_reset.clicked.connect(self._on_reset_camera)
        toolbar.addWidget(btn_reset)

        toolbar.addSeparator()

        btn_stl = QPushButton("Экспорт STL")
        btn_stl.setObjectName("btn_stl")
        btn_stl.clicked.connect(self._on_export_stl)
        toolbar.addWidget(btn_stl)

        btn_obj = QPushButton("Экспорт OBJ")
        btn_obj.setObjectName("btn_obj")
        btn_obj.clicked.connect(self._on_export_obj)
        toolbar.addWidget(btn_obj)

        toolbar.addSeparator()

        # Инфо о меше
        self._mesh_info_label = QLabel("  Вершин: —  |  Граней: —")
        self._mesh_info_label.setStyleSheet("color: #6c7086;")
        toolbar.addWidget(self._mesh_info_label)

    def _setup_central(self):
        splitter = QSplitter(Qt.Horizontal)

        # Левая панель параметров
        self._params_panel = ParamsPanel(self._params)
        self._params_panel.paramsChanged.connect(self._on_params_changed)
        splitter.addWidget(self._params_panel)

        # Правый 3D-вьюпорт
        self._viewport = Viewport3D()
        splitter.addWidget(self._viewport)

        splitter.setSizes([330, 970])
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)

        self.setCentralWidget(splitter)

    def _setup_statusbar(self):
        self._status = QStatusBar()
        self.setStatusBar(self._status)
        self._status.showMessage("Готово. Измените параметры для обновления модели.")

    # ──────────────────── Обработчики ────────────────────

    def _on_params_changed(self, params: GilzaParams):
        """Параметры изменились — запускаем дебаунс-таймер."""
        self._params = params
        self._status.showMessage("⏳ Перестраиваю модель...")
        self._update_timer.start()

    def _do_update_mesh(self):
        """Фактическое обновление меша (вызывается по таймеру)."""
        try:
            self._viewport.update_mesh(self._params)
            # Считаем статистику
            from app.core.gilza_builder import build_gilza_mesh
            verts, faces = build_gilza_mesh(self._params)
            self._mesh_info_label.setText(
                f"  Вершин: {len(verts):,}  |  Граней: {len(faces):,}"
            )
            self._status.showMessage("Модель обновлена.")
        except Exception as e:
            self._status.showMessage(f"Ошибка: {e}")

    def _on_reset_camera(self):
        self._viewport.reset_camera()

    def _on_export_stl(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить STL", "gilza.stl", "STL файл (*.stl)"
        )
        if not path:
            return
        self._status.showMessage("Экспортирую STL...")
        if export_stl(self._params, path):
            self._status.showMessage(f"STL сохранен: {path}")
            QMessageBox.information(self, "Готово", f"STL сохранен:\n{path}")
        else:
            QMessageBox.critical(self, "Ошибка", "Не удалось сохранить STL.")

    def _on_export_obj(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить OBJ", "gilza.obj", "OBJ файл (*.obj)"
        )
        if not path:
            return
        self._status.showMessage("Экспортирую OBJ...")
        if export_obj(self._params, path):
            self._status.showMessage(f"OBJ сохранен: {path}")
            QMessageBox.information(self, "Готово", f"OBJ сохранен:\n{path}")
        else:
            QMessageBox.critical(self, "Ошибка", "Не удалось сохранить OBJ.")
