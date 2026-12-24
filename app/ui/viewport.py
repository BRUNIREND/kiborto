# -*- coding: utf-8 -*-
"""3D-просмотр модели (PyVista/VTK) в карточке, как на макете 04_editor.png.

Кнопки масштаба и индикатор «Обновление модели» вынесены за пределы
OpenGL-области: на Windows нативное окно VTK перекрывает любые виджеты поверх себя.
"""
from __future__ import annotations

import logging
from typing import Optional

import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QStackedWidget, QVBoxLayout, QWidget

from app.ui import icons
from app.ui.theme import C
from app.ui.widgets import Card, Pill, Spinner, Toggle, button, fade_in, icon_button, label, set_prop

log = logging.getLogger("viewport")

try:
    import pyvista as pv
    from pyvistaqt import QtInteractor
    _IMPORT_ERROR = None
except Exception as exc:  # pragma: no cover — зависит от окружения
    pv = None
    QtInteractor = None
    _IMPORT_ERROR = exc


def _rgb(hex_color: str) -> tuple:
    h = hex_color.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


class ViewportCard(Card):
    def __init__(self, parent=None):
        super().__init__(parent, shadow=False, name="ViewCard")
        self._mesh = None
        self._mount = None
        self._mount_actor = None
        self._shadow_actor = None
        self._actor = None
        self._floor_actor = None
        self._has_view = False
        self._message_action = None

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 14, 14, 12)
        root.setSpacing(8)

        head = QHBoxLayout()
        head.addWidget(label("3D-просмотр", "ViewTitle"))
        head.addStretch(1)
        self.demo_badge = label("Демо-режим: модель без Blender", "DemoBadge")
        self.demo_badge.hide()
        head.addWidget(self.demo_badge)
        # v2: индикатор расчёта — всегда виден, пока есть модель: черновой вид → уточняю → готово
        self.status = Pill()
        self.status.setObjectName("CalcStatus")
        st = QHBoxLayout(self.status)
        st.setContentsMargins(10, 4, 12, 4)
        st.setSpacing(6)
        self.spinner = Spinner()
        self.status_icon = QLabel()
        self.status_text = label("", "CalcStatusText")
        st.addWidget(self.spinner)
        st.addWidget(self.status_icon)
        st.addWidget(self.status_text)
        self.status.hide()
        self._quality = None
        # крепление стоит внутри: без прозрачной стенки его не видно
        self._fit_problem = False
        self.mount_box = QWidget()
        mb = QHBoxLayout(self.mount_box)
        mb.setContentsMargins(0, 0, 10, 0)
        mb.setSpacing(8)
        mb.addWidget(label("Показать крепление", "MutedSmall"))
        self.mount_toggle = Toggle()
        self.mount_toggle.setAccessibleName("Показать крепление")
        self.mount_toggle.setToolTip("Сделать оболочку полупрозрачной, чтобы видеть крепление внутри")
        self.mount_toggle.toggled.connect(self._apply_xray)
        mb.addWidget(self.mount_toggle)
        self.mount_box.hide()
        head.addWidget(self.mount_box)
        head.addWidget(self.status)
        root.addLayout(head)

        body = QHBoxLayout()
        body.setSpacing(10)
        self.stack = QStackedWidget()
        body.addWidget(self.stack, 1)

        side = QVBoxLayout()
        side.setSpacing(8)
        side.addSpacing(54)
        self.btn_in = icon_button(icons.PLUS, "Приблизить", 18, "ViewButton", lambda: self.zoom(1.25))
        self.btn_out = icon_button(icons.MINUS, "Отдалить", 18, "ViewButton", lambda: self.zoom(0.8))
        self.btn_fit = icon_button(icons.FIT, "Исходный ракурс", 18, "ViewButton", self.reset_view)
        for b in (self.btn_in, self.btn_out, self.btn_fit):
            side.addWidget(b)
        side.addStretch(1)
        body.addLayout(side)
        root.addLayout(body, 1)

        foot = QHBoxLayout()
        mouse = QLabel()
        mouse.setPixmap(icons.render(icons._stroke(icons.MOUSE, 16, C.MUTED, 1.6), 16, 16))
        foot.addWidget(mouse)
        foot.addWidget(label("Левая кнопка мыши — повернуть, колесо — приблизить, Shift + левая кнопка — сдвинуть",
                             "MutedSmall"))
        foot.addStretch(1)
        # v2: легенда — оболочка и крепление подписаны, а не только раскрашены
        self.legend = Pill()
        self.legend.setObjectName("Legend")
        lg = QHBoxLayout(self.legend)
        lg.setContentsMargins(10, 3, 12, 3)
        lg.setSpacing(6)
        for name, color in (("Оболочка", C.MODEL), ("Крепление", C.MOUNT)):
            dot = QLabel()
            dot.setPixmap(icons.render(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10">'
                                       f'<circle cx="5" cy="5" r="5" fill="{color}"/></svg>', 10, 10))
            lg.addWidget(dot)
            lg.addWidget(label(name, "LegendText"))
            lg.addSpacing(6)
        self.legend.hide()
        foot.addWidget(self.legend)
        root.addLayout(foot)
        self._section_actor = None

        # страница с сообщением (нет модели / ошибка / модуль не найден)
        self.message_page = QWidget()
        mp = QVBoxLayout(self.message_page)
        mp.addStretch(1)
        self.message_spinner = Spinner(28)
        mp.addWidget(self.message_spinner, 0, Qt.AlignCenter)
        mp.addSpacing(10)
        self.message_title = label("", "HintHeading", wrap=True)
        self.message_title.setAlignment(Qt.AlignCenter)
        self.message_text = label("", "Muted", wrap=True)
        self.message_text.setAlignment(Qt.AlignCenter)
        self.message_btn = button("Повторить", "Secondary")
        self.message_btn.hide()
        mp.addWidget(self.message_title)
        mp.addWidget(self.message_text)
        mp.addWidget(self.message_btn, 0, Qt.AlignCenter)
        mp.addStretch(1)
        self.stack.addWidget(self.message_page)

        self.plotter = None
        if QtInteractor is None:
            self.show_message("3D-просмотр недоступен",
                              "Не установлены компоненты визуализации (pyvista, pyvistaqt).")
            log.error("pyvista недоступен: %s", _IMPORT_ERROR)
        else:
            self._init_plotter()
            self.show_message("Подготовка модели…", "Модуль расчёта формы запускается. Это занимает несколько секунд.",
                              busy=True)

    # ── VTK ───────────────────────────────────────────────────────────
    def _init_plotter(self):
        self.plotter = QtInteractor(self.stack, auto_update=False)
        self.plotter.set_background(C.VIEW_BOTTOM, top=C.VIEW_TOP)
        try:
            self.plotter.enable_anti_aliasing("fxaa")
        except Exception:
            pass
        try:
            self.plotter.enable_terrain_style(mouse_wheel_zooms=True, shift_pans=True)
        except Exception:
            log.debug("terrain style недоступен", exc_info=True)
        self._add_orientation_cube()
        self.stack.addWidget(self.plotter.interactor)

    def _add_orientation_cube(self):
        """Белый куб ориентации с буквами осей в углу, как на макете."""
        try:
            from vtkmodules.vtkRenderingAnnotation import vtkAnnotatedCubeActor
            cube = vtkAnnotatedCubeActor()
            for face, txt in (("XPlus", "X"), ("XMinus", "X"), ("YPlus", "Y"), ("YMinus", "Y"),
                              ("ZPlus", "Z"), ("ZMinus", "Z")):
                getattr(cube, f"Set{face}FaceText")(txt)
                getattr(cube, f"Get{face}FaceProperty")().SetColor(*_rgb(C.ACCENT))
            cube.SetFaceTextScale(0.38)
            prop = cube.GetCubeProperty()
            prop.SetColor(1.0, 1.0, 1.0)
            prop.SetAmbient(0.6)
            prop.SetDiffuse(0.5)
            cube.SetTextEdgesVisibility(False)
            cube.SetCubeVisibility(True)
            cube.GetAssembly()
            self.plotter.add_orientation_widget(cube, interactive=False, viewport=(0.86, 0.80, 1.0, 1.0))
            return
        except Exception:
            log.debug("куб ориентации недоступен", exc_info=True)
        try:
            self.plotter.add_axes(interactive=False, line_width=3, viewport=(0.86, 0.82, 1.0, 1.0),
                                  x_color="#D85A30", y_color="#1D9E75", z_color=C.MODEL,
                                  color=C.TEXT_LABEL)
        except Exception:
            log.debug("оси не добавлены", exc_info=True)

    def _update_shadow(self):
        """Мягкая тень-пятно под моделью: диск с прозрачностью от центра к краю."""
        b = self._mesh.bounds
        rx, ry = (b[1] - b[0]) / 2, (b[3] - b[2]) / 2
        r = max(rx, ry) * 1.7
        if r <= 0:
            return
        if self._shadow_actor is not None:
            self.plotter.remove_actor(self._shadow_actor, render=False)
        disc = pv.Disc(center=((b[0] + b[1]) / 2, (b[2] + b[3]) / 2, b[4] + r * 0.004),
                       inner=0.0, outer=r, normal=(0, 0, 1), r_res=12, c_res=72)
        pts = disc.points
        cx, cy = pts[:, 0].mean(), pts[:, 1].mean()
        dist = np.hypot(pts[:, 0] - cx, pts[:, 1] - cy) / r          # 0 в центре, 1 на краю
        disc.points[:, 0] = cx + (pts[:, 0] - cx) * (rx / max(rx, ry))
        disc.points[:, 1] = cy + (pts[:, 1] - cy) * (ry / max(rx, ry))
        t = np.clip((1.0 - dist) / 0.45, 0, 1)                      # край тени — мягкий
        alpha = (t * t * (3 - 2 * t)) * 0.30
        disc["d"] = dist
        try:
            self._shadow_actor = self.plotter.add_mesh(
                disc, scalars="d", cmap=[C.SHADOW, C.SHADOW], opacity=alpha, show_scalar_bar=False,
                lighting=False, pickable=False, reset_camera=False)
        except Exception:
            log.debug("тень не добавлена", exc_info=True)
            self._shadow_actor = None

    def set_mesh(self, vertices: np.ndarray, triangles: np.ndarray, shell_tris: Optional[int] = None,
                 mount_stale: bool = False) -> None:
        """Оболочка — первые shell_tris треугольников, дальше детали крепления (другим цветом).

        mount_stale — крепление от прошлой формы: торчало бы сквозь стенку, поэтому прячем."""
        if self.plotter is None or len(triangles) == 0:
            return
        vertices = np.asarray(vertices, dtype=np.float32)
        n = shell_tris if shell_tris and shell_tris < len(triangles) else len(triangles)
        mesh = self._poly(vertices, triangles[:n])
        if self._mesh is None:
            self._mesh = mesh
            self._actor = self.plotter.add_mesh(
                self._mesh, color=C.MODEL, smooth_shading=True, specular=0.5, specular_power=30,
                ambient=0.3, diffuse=0.85, show_edges=False)
        else:
            self._mesh.copy_from(mesh, deep=True)
        # детали крепления
        if n < len(triangles):
            parts = self._poly(vertices, triangles[n:])
            if self._mount is None:
                self._mount = parts
                self._mount_actor = self.plotter.add_mesh(
                    self._mount, color=C.MOUNT, smooth_shading=True, specular=0.3, ambient=0.35,
                    diffuse=0.8, reset_camera=False)
            else:
                self._mount.copy_from(parts, deep=True)
                self._mount_actor.SetVisibility(not mount_stale)
        elif self._mount_actor is not None:
            self._mount_actor.SetVisibility(False)
        self.legend.setVisible(n < len(triangles))
        self.mount_box.setVisible(n < len(triangles))
        self._update_floor()
        self._update_shadow()
        self.stack.setCurrentWidget(self.plotter.interactor)
        if not self._has_view:
            self._has_view = True
            self.reset_view()
        self.plotter.render()

    def set_fit_problem(self, on: bool) -> None:
        """Крепление не помещается — стенка прозрачная, даже если переключатель выключен."""
        self._fit_problem = on
        self._apply_xray()

    def _apply_xray(self, *_) -> None:
        if self._actor is None:
            return
        on = self._fit_problem or self.mount_toggle.isChecked()
        prop = self._actor.GetProperty()
        target = 0.35 if on else 1.0
        if abs(prop.GetOpacity() - target) > 1e-3:
            prop.SetOpacity(target)
            if self.plotter is not None:
                try:            # без послойной отрисовки дальняя стенка закрывает крепление
                    if on:
                        self.plotter.enable_depth_peeling(8, 0.0)
                    else:
                        self.plotter.disable_depth_peeling()
                except Exception:
                    log.debug("послойная прозрачность недоступна", exc_info=True)
                self.plotter.render()

    def show_section(self, z_from_m: float, z_to_m: float) -> None:
        """«Показать место»: подсветить полосу высот, где крепление упирается, и навести на неё камеру."""
        if self.plotter is None or self._mesh is None:
            return
        # полупрозрачное кольцо-полоса вокруг сечения оболочки на этих высотах
        z0, z1 = min(z_from_m, z_to_m) - 0.003, max(z_from_m, z_to_m) + 0.003
        pts = np.asarray(self._mesh.points)
        band = pts[(pts[:, 2] >= z0) & (pts[:, 2] <= z1)]
        if len(band) == 0:
            band = pts
        cx, cy = band[:, 0].mean(), band[:, 1].mean()
        r = float(np.hypot(band[:, 0] - cx, band[:, 1] - cy).max()) + 0.006
        slab = pv.Cylinder(center=(cx, cy, (z0 + z1) / 2), direction=(0, 0, 1), radius=r,
                           height=max(z1 - z0, 0.004), resolution=72, capping=False)
        b = (cx - r, cx + r, cy - r, cy + r)
        self.clear_section(render=False)
        self._section_actor = self.plotter.add_mesh(
            slab, color=C.WARNING_BORDER, opacity=0.45, lighting=False, pickable=False, reset_camera=False)
        self.set_fit_problem(True)
        center = np.array([cx, cy, (z0 + z1) / 2])
        radius = max(r, 0.5 * (z1 - z0)) * 1.6
        direction = np.array([0.55, -1.0, 0.45])
        direction /= np.linalg.norm(direction)
        cam = self.plotter.camera
        dist = radius / np.sin(np.radians(cam.view_angle or 30.0) / 2) * 1.25
        cam.focal_point = tuple(center)
        cam.position = tuple(center + direction * dist)
        cam.up = (0.0, 0.0, 1.0)
        self.plotter.renderer.ResetCameraClippingRange()
        self.plotter.render()

    def clear_section(self, render: bool = True) -> None:
        if self._section_actor is not None and self.plotter is not None:
            self.plotter.remove_actor(self._section_actor, render=render)
        self._section_actor = None

    @staticmethod
    def _poly(vertices, triangles):
        used = np.unique(triangles)                    # только свои вершины — без висящих точек
        remap = np.full(len(vertices), -1, dtype=np.int64)
        remap[used] = np.arange(len(used))
        tri = remap[triangles.astype(np.int64)]
        faces = np.hstack([np.full((len(tri), 1), 3, dtype=np.int64), tri]).ravel()
        mesh = pv.PolyData(vertices[used], faces)
        return mesh.compute_normals(cell_normals=False, split_vertices=False, auto_orient_normals=False)

    def _update_floor(self):
        b = self._mesh.bounds
        size = max(b[1] - b[0], b[3] - b[2], (b[5] - b[4]) * 0.6) * 1.6
        if size <= 0:
            return
        if self._floor_actor is not None:
            self.plotter.remove_actor(self._floor_actor, render=False)
        cx, cy = (b[0] + b[1]) / 2, (b[2] + b[3]) / 2
        floor = pv.Plane(center=(cx, cy, b[4] - size * 0.002), direction=(0, 0, 1),
                         i_size=size, j_size=size, i_resolution=16, j_resolution=16)
        self._floor_actor = self.plotter.add_mesh(floor, style="wireframe", color=C.GRID,
                                                  line_width=1, lighting=False, pickable=False,
                                                  reset_camera=False)

    def reset_view(self):
        """Исходный ракурс: камера смотрит на модель спереди-сбоку-сверху, модель занимает ~80% высоты."""
        if self.plotter is None or self._mesh is None:
            return
        b = self._mesh.bounds
        center = np.array([(b[0] + b[1]) / 2, (b[2] + b[3]) / 2, (b[4] + b[5]) / 2])
        radius = 0.5 * float(np.linalg.norm([b[1] - b[0], b[3] - b[2], b[5] - b[4]]))
        direction = np.array([0.55, -1.0, 0.32])
        direction /= np.linalg.norm(direction)
        cam = self.plotter.camera
        angle = np.radians(cam.view_angle or 30.0)
        dist = radius / np.sin(angle / 2) * 1.18
        cam.focal_point = tuple(center)
        cam.position = tuple(center + direction * dist)
        cam.up = (0.0, 0.0, 1.0)
        self.plotter.renderer.ResetCameraClippingRange()
        self.plotter.render()

    def zoom(self, factor: float):
        if self.plotter is not None and self._mesh is not None:
            self.plotter.camera.zoom(factor)
            self.plotter.render()

    # ── состояние ─────────────────────────────────────────────────────
    def set_busy(self, text: Optional[str]) -> None:
        """text — идёт расчёт («Обновляю модель…»); None — расчёт закончился, показать качество модели."""
        if text:
            self._set_status("busy", text)
        elif self._quality:
            self.set_quality(self._quality)
        else:
            self.status.hide()

    def set_quality(self, quality: str) -> None:
        """Что сейчас на экране: preview — черновой вид, final — точная модель."""
        self._quality = quality
        if quality == "preview":
            self._set_status("draft", "Черновой вид")
            self.status.setToolTip("Модель построена быстро, без мелких деталей. Точная появится через секунду "
                                   "после последней правки; выгрузка всегда идёт в полном качестве")
        else:
            self._set_status("ready", "Готово")
            self.status.setToolTip("На экране точная модель")

    def _set_status(self, kind: str, text: str) -> None:
        was = self.status.isVisible() and self.status_text.property("kind") == kind
        set_prop(self.status_text, "kind", kind)
        self.status_text.setText(text)
        self.spinner.setVisible(kind == "busy")
        body, color = {"draft": (icons.DRAFT, C.MUTED), "ready": (icons.CHECK, C.SUCCESS),
                       "error": (icons.ALERT, C.ERROR)}.get(kind, (None, None))
        if body:
            self.status_icon.setPixmap(icons.render(icons._stroke(body, 14, color, 2.0), 14, 14))
        self.status_icon.setVisible(bool(body))
        if not self.status.isVisible():
            self.status.show()
            fade_in(self.status, 150)
        elif not was and kind == "ready":
            fade_in(self.status, 150)

    def set_status_error(self, text: str) -> None:
        self._set_status("error", text)

    def is_busy(self) -> bool:
        """Идёт расчёт модели (индикатор показывает «Обновляю / Уточняю модель…»)."""
        return self.status.isVisible() and self.status_text.property("kind") == "busy"

    def set_demo(self, on: bool) -> None:
        self.demo_badge.setVisible(on)

    def show_message(self, title: str, text: str, action: Optional[str] = None, on_action=None,
                     busy: bool = False) -> None:
        self.message_spinner.setVisible(busy)
        self.message_title.setText(title)
        self.message_text.setText(text)
        if self._message_action is not None:
            self.message_btn.clicked.disconnect(self._message_action)
            self._message_action = None
        if action and on_action:
            self.message_btn.setText(action)
            self.message_btn.clicked.connect(on_action)
            self._message_action = on_action
            self.message_btn.show()
        else:
            self.message_btn.hide()
        self.stack.setCurrentWidget(self.message_page)

    def has_model(self) -> bool:
        return self._mesh is not None

    def close_plotter(self):
        if self.plotter is not None:
            try:
                self.plotter.close()
            except Exception:
                pass
