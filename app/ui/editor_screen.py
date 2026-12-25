# -*- coding: utf-8 -*-
"""Редактор оболочки (макет 04_editor.png): верхняя панель, параметры 40%, 3D 60%."""
from __future__ import annotations

import logging
from typing import Optional

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QKeySequence, QPainter, QShortcut
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from app.core import settings as settings_store
from app.core.fit import describe as describe_fit, headline as fit_headline, problem_span_mm
from app.core.params import ParamCatalog
from app.core.repository import ProjectRepository
from app.core.session import ProjectSession
from app.engine.client import BUSY, FAILED, READY, STARTING
from app.ui import icons
from app.ui.dialogs import HintDialog
from app.ui.export_dialog import ExportDialog
from app.ui.params_panel import ParamsPanel
from app.ui.viewport import ViewportCard
from app.ui.widgets import Card, CardBack, MessageDialog, Toast, button, icon_button, label, separator

log = logging.getLogger("editor")

DEBOUNCE_MS = 150      # пауза после ввода перед быстрым пересчётом
REFINE_MS = 900        # пауза перед пересчётом в полном качестве


class TopBar(Card):
    backRequested = Signal()
    guideRequested = Signal()
    settingsRequested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(18, 8, 14, 8)
        lay.setSpacing(14)
        logo = QLabel()
        logo.setPixmap(icons.asset_or_svg("logo", icons.LOGO, 112, 38))
        lay.addWidget(logo)
        lay.addWidget(separator(vertical=True))
        lay.addWidget(label("Редактор оболочки", "TopTitle"))
        lay.addStretch(1)
        back = button("Проекты", "Ghost", self.backRequested.emit)
        back.setIcon(icons.icon(icons.ARROW_LEFT, 16))
        lay.addWidget(back)
        lay.addWidget(separator(vertical=True))
        lay.addWidget(icon_button(icons.HELP, "Обучение и подсказки", 22, on_click=self.guideRequested.emit))
        lay.addWidget(icon_button(icons.GEAR, "Настройки", 22, on_click=self.settingsRequested.emit))
        self.setFixedHeight(56)


class EditorScreen(QWidget):
    backRequested = Signal()
    guideRequested = Signal()
    settingsRequested = Signal()

    def __init__(self, catalog: ParamCatalog, repo: ProjectRepository, engine_ref, settings_ref, parent=None):
        super().__init__(parent)
        self.setObjectName("EditorScreen")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.catalog = catalog
        self.repo = repo
        self._engine_ref = engine_ref          # callable → GeometryEngine | None
        self._settings_ref = settings_ref      # callable → dict
        self.session: Optional[ProjectSession] = None
        self._view_seq = 0
        self._shown_seq = 0
        q = catalog.engine.quality
        self._needs_refine = q.get("preview", {}) != q.get("final", {})   # превью отличается от финала
        self._export: Optional[ExportDialog] = None
        self._last_fit: Optional[dict] = None
        self._shown_quality = "final"

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 14)
        root.setSpacing(12)
        self.top = TopBar()
        self.top.backRequested.connect(self.backRequested)
        self.top.guideRequested.connect(self.guideRequested)
        self.top.settingsRequested.connect(self.settingsRequested)
        root.addWidget(self.top)

        body = QHBoxLayout()
        body.setSpacing(14)
        self.panel = ParamsPanel(catalog, advanced=bool(settings_ref().get("advanced_mode", False)))
        self.panel.advancedToggled.connect(self._save_advanced)
        self.viewport = ViewportCard()
        body.addWidget(self.panel, 40)
        body.addWidget(self.viewport, 60)
        root.addLayout(body, 1)
        self._backs = [CardBack(self, self.top), CardBack(self, self.panel)]

        self.panel.paramEdited.connect(self._on_edit)
        self.panel.paramCommitted.connect(self._on_commit)
        self.panel.helpRequested.connect(self.show_hint)
        self.panel.saveRequested.connect(self.save)
        self.panel.exportRequested.connect(self.export)
        self.panel.showFitRequested.connect(self.show_fit_problem)

        # v2: горячие клавиши (подсказаны в кнопках и в обучении)
        for keys, slot in (("Ctrl+S", self.save), ("Ctrl+E", self.export)):
            sc = QShortcut(QKeySequence(keys), self)
            sc.setContext(Qt.WidgetWithChildrenShortcut)
            sc.activated.connect(slot)

        self._debounce = QTimer(self)
        self._debounce.setSingleShot(True)
        self._debounce.setInterval(DEBOUNCE_MS)
        self._debounce.timeout.connect(self._request_model)
        # после паузы в редактировании — пересчёт в полном качестве
        self._refine = QTimer(self)
        self._refine.setSingleShot(True)
        self._refine.setInterval(REFINE_MS)
        self._refine.timeout.connect(self._request_refine)

    def paintEvent(self, ev):
        super().paintEvent(ev)
        p = QPainter(self)
        for back in self._backs:
            back.paint(p)

    def _save_advanced(self, on: bool) -> None:
        data = self._settings_ref()
        data["advanced_mode"] = on
        try:
            settings_store.save(data)
        except Exception:
            log.exception("Не удалось сохранить режим панели параметров")

    # ── проект ────────────────────────────────────────────────────────
    def open_session(self, session: ProjectSession) -> None:
        self.session = session
        self.panel.load(session)
        self._request_model()

    def _on_edit(self, pid: str, text: str) -> None:
        if not self.session:
            return
        changed = self.session.set_text(pid, text)
        self.panel.refresh(self.session)
        self._refine.stop()
        if changed:
            self._debounce.start()

    def _on_commit(self, pid: str) -> None:
        if not self.session:
            return
        self.session.confirm(pid)
        self.panel.refresh(self.session)

    def show_hint(self, pid: str) -> None:
        self.panel.set_help_active(pid, True)
        try:
            HintDialog(self, self.catalog.get(pid), self.session.hint_mark(pid)).exec()
        finally:
            self.panel.set_help_active(pid, False)

    # ── модель ────────────────────────────────────────────────────────
    def _request_model(self) -> None:
        engine = self._engine_ref()
        if not self.session or engine is None:
            return
        self._refine.stop()
        self._view_seq = engine.request_view(self.session.engine_inputs(), quality="preview")
        if engine.state in (READY, BUSY):
            self.viewport.set_busy("Обновляю модель…")

    def _request_refine(self) -> None:
        engine = self._engine_ref()
        if not self.session or engine is None or engine.state not in (READY, BUSY):
            return
        self._view_seq = engine.request_view(self.session.engine_inputs(), quality="final")
        self.viewport.set_busy("Уточняю модель…")

    def on_engine_event(self, kind: str, data: dict) -> None:
        if kind == "state":
            state = data["state"]
            if state == STARTING and not self.viewport.has_model():
                self.viewport.show_message("Подготовка модели…", "Модуль расчёта формы запускается. "
                                           "Это занимает несколько секунд.", busy=True)
            elif state == READY and not self.session:
                self.viewport.set_busy(None)
        elif kind == "ready":
            engine = self._engine_ref()
            self.viewport.set_demo(bool(engine and engine.info.get("engine") == "demo"))
            if self.session:
                self._request_model()
        elif kind == "mesh":
            log.info("Модель (%s) за %s мс, %s треугольников", data["meta"].get("quality"),
                     data["meta"].get("elapsed_ms"), len(data["triangles"]))
            if data["tag"] == "export":
                if self._export is not None and data["seq"] == self._export.seq:
                    self._export.on_mesh(data["vertices"], data["triangles"], data["meta"])
                return
            if data["seq"] <= self._shown_seq:
                return                            # пришёл ответ старее показанного
            self._shown_seq = data["seq"]
            parts = data["meta"].get("parts") or {}
            self.viewport.set_mesh(data["vertices"], data["triangles"],
                                   parts.get("shell_tris"), mount_stale=bool(parts.get("stale")))
            self._last_fit = data["meta"].get("fit")
            fit_text = describe_fit(self._last_fit)
            self.panel.set_fit(fit_headline(self._last_fit), describe_fit(self._last_fit, with_head=False))
            self.viewport.set_fit_problem(bool(fit_text))
            if not fit_text:
                self.viewport.clear_section()
            quality = data["meta"].get("quality") or "final"
            self._shown_quality = "final" if not self._needs_refine else quality
            if data["seq"] >= self._view_seq:     # промежуточные модели показываем, индикатор держим
                self.viewport.set_quality(self._shown_quality)
                self.viewport.set_busy(None)
                if data["meta"].get("quality") == "preview" and self._needs_refine:
                    self._refine.start()
        elif kind == "error":
            if data.get("tag") == "export" and self._export is not None:
                self._export.on_error(data["message"])
                return
            if data.get("fatal"):
                if self._export is not None:
                    self._export.on_error(data["message"])
                if self.viewport.has_model():
                    self.viewport.set_status_error("Модуль расчёта остановлен")
                else:
                    self.viewport.show_message("Модель не построена", data["message"],
                                               "Перезапустить", self._restart_engine)
            else:
                # ошибка конкретного расчёта — оставляем последнюю корректную модель
                log.warning("Расчёт не удался: %s", data.get("message"))
                if data.get("seq", 0) >= self._view_seq:
                    self.viewport.set_status_error("Модель не построилась при этих значениях — "
                                                   "показан последний вариант")

    def show_fit_problem(self) -> None:
        """«Показать место» на плашке: камера на сечение, где крепление упирается в стенку."""
        span = problem_span_mm(self._last_fit)
        if span is not None:
            self.viewport.show_section(span[0] / 1000.0, span[1] / 1000.0)

    def engine_replaced(self) -> None:
        """Новый экземпляр движка — нумерация запросов начинается заново."""
        self._view_seq = 0
        self._shown_seq = 0

    def show_engine_unavailable(self, message: str) -> None:
        self.viewport.show_message("Модуль расчёта формы недоступен", message)

    def _restart_engine(self):
        engine = self._engine_ref()
        if engine is not None:
            engine.restart()

    # ── сохранение и выгрузка ─────────────────────────────────────────
    def save(self) -> bool:
        s = self.session
        if not s:
            return False
        if s.has_errors():
            MessageDialog.info(self, "Есть ошибки в параметрах",
                               "Исправьте поля, отмеченные красным, и сохраните проект ещё раз.")
            return False
        try:
            if s.project_id is None:
                pid = self.repo.create(s.patient_name, s.notes, s.snapshot())
            else:
                pid = s.project_id
                self.repo.save(pid, s.patient_name, s.notes, s.snapshot())
            s.mark_saved(pid)
        except Exception as exc:
            log.exception("Ошибка сохранения")
            choice = MessageDialog.ask(
                self, "Не удалось сохранить проект",
                "Введённые данные остаются в редакторе. Попробуйте ещё раз.",
                [("Закрыть", "Secondary"), ("Повторить", "Primary")], details=str(exc))
            return self.save() if choice == 1 else False
        Toast.show_text(self.panel, "Проект сохранён")
        return True

    def export(self) -> None:
        s = self.session
        engine = self._engine_ref()
        if not s:
            return
        if s.has_errors():
            MessageDialog.info(self, "Выгрузка невозможна",
                               "Исправьте поля, отмеченные красным, и повторите выгрузку.")
            return
        if engine is None or engine.state == FAILED:
            MessageDialog.info(self, "Выгрузка невозможна",
                               "Модуль расчёта формы не запущен. Откройте «Настройки» и перезапустите его.")
            return
        unconfirmed = s.unconfirmed()
        if unconfirmed:
            names = "\n".join("• " + self.catalog.get(pid).label for pid in unconfirmed)
            choice = MessageDialog.ask(
                self, "Есть неподтверждённые значения",
                f"Эти параметры остались со значениями по умолчанию:\n{names}\n\n"
                "Проверьте их перед печатью.",
                [("Вернуться к параметрам", "Secondary"), ("Всё равно выгрузить", "Primary")], width=520)
            if choice != 1:
                return
        fit_text = describe_fit(self._last_fit)
        if fit_text:
            choice = MessageDialog.ask(
                self, "Крепление не помещается", fit_text + "\n\nОболочку можно выгрузить, но крепление внутрь не встанет.",
                [("Вернуться к параметрам", "Secondary"), ("Всё равно выгрузить", "Primary")], width=540)
            if choice != 1:
                return
        dlg = ExportDialog(self, s.patient_name, self.catalog.engine, self._settings_ref(),
                           lambda: engine.request_export(s.engine_inputs()))
        self._export = dlg
        try:
            dlg.exec()
        finally:
            self._export = None
