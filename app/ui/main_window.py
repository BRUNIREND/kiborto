# -*- coding: utf-8 -*-
"""Главное окно: стартовый экран ↔ редактор, модуль расчёта, база проектов."""
from __future__ import annotations

import logging
from typing import Optional

from PySide6.QtCore import QObject, QSize, Signal
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import QMainWindow, QStackedWidget, QWidget

from app.core import assembly, settings as settings_store
from app.core.params import ParamCatalog
from app.core.repository import ProjectRepository
from app.core.session import ProjectSession
from app.engine.client import GeometryEngine
from app.engine.locate import EngineNotFound, locate
from app.paths import database_path, resource
from app.ui import icons, motion
from app.ui.dialogs import AssemblyDialog, GuideDialog, HintDialog, NewProjectDialog, OpenProjectDialog, SettingsDialog
from app.ui.editor_screen import EditorScreen
from app.ui.start_screen import StartScreen
from app.ui.widgets import MessageDialog

log = logging.getLogger("main")


class EngineBridge(QObject):
    """Переносит события движка из фоновых потоков в поток интерфейса."""
    event = Signal(str, object)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Kiborto — моделирование косметической оболочки")
        app_icon = resource("assets", "ui", "app.png")
        self.setWindowIcon(QIcon(str(app_icon)) if app_icon.exists() else QIcon(icons.render(icons.START_NEW, 64, 64)))
        self.setMinimumSize(QSize(1100, 700))
        self.resize(1360, 840)

        self.catalog = ParamCatalog.load()
        self.repo = ProjectRepository(database_path())
        self.settings = settings_store.load()
        motion.set_mode(self.settings.get("motion", "system"))
        self.engine: Optional[GeometryEngine] = None
        self.engine_error: Optional[str] = None
        self.bridge = EngineBridge()
        self.bridge.event.connect(self._on_engine_event)

        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)
        self.start = StartScreen()
        self.editor = EditorScreen(self.catalog, self.repo, lambda: self.engine, lambda: self.settings)
        self.stack.addWidget(self.start)
        self.stack.addWidget(self.editor)

        self.start.newProject.connect(self.new_project)
        self.start.openProject.connect(self.open_project)
        self.start.openGuide.connect(self.show_guide)
        self.editor.backRequested.connect(self.back_to_start)
        self.editor.guideRequested.connect(self.show_guide)
        self.editor.settingsRequested.connect(self.show_settings)

        self._start_engine()

    # ── модуль расчёта ────────────────────────────────────────────────
    def _start_engine(self) -> None:
        if self.engine is not None:
            self.engine.stop()
            self.engine = None
        self.editor.engine_replaced()
        try:
            launch = locate(self.settings)
        except EngineNotFound as exc:
            self.engine_error = str(exc)
            log.error(self.engine_error)
            self.editor.show_engine_unavailable(
                "Программа установлена не полностью: не найден модуль расчёта формы. "
                "Обратитесь к администратору.\n\n" + self.engine_error)
            return
        self.engine_error = None
        log.info("Движок: %s", launch.description)
        self.engine = GeometryEngine(launch, lambda k, d: self.bridge.event.emit(k, d))
        self.engine.start()
        if self.editor.session:
            self.editor.open_session(self.editor.session)

    def _on_engine_event(self, kind: str, data: dict) -> None:
        self.editor.on_engine_event(kind, data)

    def engine_status(self) -> str:
        if self.engine_error:
            return f"Не найден. {self.engine_error}"
        if self.engine is None:
            return "Не запущен"
        info = self.engine.info
        state = {"starting": "запускается", "ready": "готов", "busy": "считает модель",
                 "failed": "остановлен из-за ошибки", "stopped": "остановлен"}.get(self.engine.state, self.engine.state)
        version = f", Blender {info.get('version')}" if info.get("engine") == "blender" else ""
        return f"{self.engine.launch.description}{version} — {state}"

    # ── сценарии ──────────────────────────────────────────────────────
    def new_project(self) -> None:
        dlg = NewProjectDialog(self)
        if not self._modal(dlg):
            return
        name, notes = dlg.values()
        session = ProjectSession.new(self.catalog, name, notes)
        try:
            # по ТЗ проект сразу записывается в базу со значениями по умолчанию
            pid = self.repo.create(name, notes, session.snapshot())
            session.mark_saved(pid)
        except Exception as exc:
            log.exception("Не удалось создать проект")
            MessageDialog.info(self, "Не удалось создать проект", "Попробуйте ещё раз.", details=str(exc))
            return
        self._open_editor(session)

    def open_project(self) -> None:
        dlg = OpenProjectDialog(self, self.repo)
        if not self._modal(dlg):
            return
        rec = dlg.selected()
        if rec is None:
            return
        session = ProjectSession.restore(self.catalog, rec.id, rec.patient_name, rec.notes,
                                         rec.created_at, self.repo.values(rec.id))
        self._open_editor(session)

    def _open_editor(self, session: ProjectSession) -> None:
        cover = motion.ScreenFade.cover(self.stack, self._snapshot)
        self.editor.open_session(session)
        self._show_screen(self.editor, cover)

    def back_to_start(self) -> None:
        if self._confirm_leave():
            cover = motion.ScreenFade.cover(self.stack, self._snapshot)
            self.editor.session = None
            self._show_screen(self.start, cover)

    def _snapshot(self) -> QPixmap:
        """Снимок текущего экрана вместе с 3D-видом."""
        shot = self.stack.grab()
        if self.stack.currentWidget() is self.editor:
            try:
                self.editor.viewport.paint_3d(shot, self.stack)
            except Exception:
                log.debug("3D-вид не попал в снимок перехода", exc_info=True)
        return shot

    def _show_screen(self, screen: QWidget, cover: Optional[motion.ScreenFade]) -> None:
        self.stack.setCurrentWidget(screen)
        if cover is not None:
            cover.leave()

    def show_guide(self) -> None:
        plan = assembly.load()
        dlg = GuideDialog(self, self.catalog, with_assembly=bool(plan.steps))
        dlg.assemblyRequested.connect(lambda: AssemblyDialog(dlg, plan).exec())
        dlg.hintRequested.connect(lambda pid: HintDialog(dlg, self.catalog.get(pid)).exec())
        self._modal(dlg)

    def show_settings(self) -> None:
        dlg = SettingsDialog(self, self.settings, self.engine_status())
        restart = []
        dlg.restartEngine.connect(lambda: (restart.append(True), dlg.accept()))
        if dlg.exec():
            changed = dlg.settings.get("blender_path") != self.settings.get("blender_path")
            self.settings.update(dlg.settings)
            settings_store.save(self.settings)
            motion.set_mode(self.settings.get("motion", "system"))
            if changed or restart:
                self._start_engine()

    def _modal(self, dlg) -> bool:
        on_start = self.stack.currentWidget() is self.start
        if on_start:
            self.start.set_blurred(True)
        try:
            return bool(dlg.exec())
        finally:
            if on_start:
                self.start.set_blurred(False)

    def _confirm_leave(self) -> bool:
        s = self.editor.session
        if not s or not s.dirty:
            return True
        choice = MessageDialog.ask(
            self, "Есть несохранённые изменения", "Сохранить изменения в проекте перед выходом?",
            [("Отмена", "Secondary"), ("Выйти без сохранения", "Danger"), ("Сохранить и выйти", "Primary")],
            width=560)
        if choice == 2:
            return self.editor.save()
        return choice == 1

    def closeEvent(self, ev) -> None:
        if self.stack.currentWidget() is self.editor and not self._confirm_leave():
            ev.ignore()
            return
        if self.engine is not None:
            self.engine.stop()
        self.editor.viewport.close_plotter()
        self.repo.close()
        super().closeEvent(ev)
