# -*- coding: utf-8 -*-
"""Левая панель редактора: пациент, параметры, сохранение и выгрузка."""
from __future__ import annotations

from typing import Dict

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QScrollArea, QToolButton, QVBoxLayout, QWidget

from app.core.params import ParamCatalog, fmt
from app.core.session import ProjectSession
from app.ui import icons
from app.ui.palette import C
from app.ui.widgets import Card, FitBanner, NumberField, Toggle, button, label, separator, set_prop


class ParamRow:
    def __init__(self, grid: QGridLayout, row: int, pid: str, text: str, unit: str, panel: "ParamsPanel",
                 lo: float = 0.0, hi: float = 0.0):
        self.pid = pid
        self.title = label(text, "ParamLabel", wrap=True)
        # v2: под названием — допустимый диапазон и пометка «не подтверждено» словами, а не только серым цветом
        self.range = label(f"{fmt(lo)}–{fmt(hi)} {unit}" if hi > lo else "", "ParamHelp")
        self.sub = label("не подтверждено", "UnconfirmedTag")
        self.sub.setToolTip("Значение по умолчанию. Подтвердите его (Enter в поле) или введите своё")
        meta = QHBoxLayout()
        meta.setSpacing(6)
        meta.setContentsMargins(0, 2, 0, 0)
        meta.addWidget(self.range)
        meta.addWidget(self.sub)
        meta.addStretch(1)
        box = QVBoxLayout()
        box.setSpacing(0)
        box.setContentsMargins(0, 0, 0, 0)
        box.addWidget(self.title)
        box.addLayout(meta)
        holder = QWidget()
        holder.setLayout(box)
        self.field = NumberField(unit)
        self.help = QToolButton()
        self.help.setObjectName("HelpButton")
        self.help.setText("?")
        self.help.setCursor(Qt.PointingHandCursor)
        self.help.setToolTip("Как выполнить замер")
        self.help.setAccessibleName(f"Как измерить: {text}")
        self.field.edit.setAccessibleName(text)
        # v2: ошибка — иконка + текст под полем, а не только красная рамка
        self.error = QWidget()
        el = QHBoxLayout(self.error)
        el.setContentsMargins(0, 2, 0, 2)
        el.setSpacing(6)
        ic = QLabel()
        ic.setPixmap(icons.render(icons._stroke(icons.ALERT, 14, C.ERROR, 2.0), 14, 14))
        el.addWidget(ic, 0, Qt.AlignTop)
        self.error_text = label("", "ParamError", wrap=True)
        el.addWidget(self.error_text, 1)
        self.error.hide()
        self._visible = True
        grid.addWidget(holder, row * 2, 0)
        grid.addWidget(self.field, row * 2, 1)
        grid.addWidget(self.help, row * 2, 2)
        grid.addWidget(self.error, row * 2 + 1, 0, 1, 3)
        self.holder = holder

        self.field.textEdited.connect(lambda t: panel.paramEdited.emit(pid, t))
        self.field.committed.connect(lambda: panel.paramCommitted.emit(pid))
        self.help.clicked.connect(lambda: panel.helpRequested.emit(pid))

    def set_visible(self, on: bool) -> None:
        self._visible = on
        for w in (self.holder, self.field, self.help):
            w.setVisible(on)
        self.error.setVisible(on and bool(self.error_text.text()))


class ParamsPanel(Card):
    paramEdited = Signal(str, str)
    paramCommitted = Signal(str)
    helpRequested = Signal(str)
    saveRequested = Signal()
    exportRequested = Signal()
    advancedToggled = Signal(bool)
    showFitRequested = Signal()

    def __init__(self, catalog: ParamCatalog, parent=None, advanced: bool = False):
        super().__init__(parent)
        self.catalog = catalog
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(4)

        root.addWidget(label("Пациент", "CaptionSmall"))
        self.patient = label("", "PatientName", wrap=True)
        root.addWidget(self.patient)
        self.subtitle = label("Косметическая оболочка голени", "Muted", wrap=True)
        root.addWidget(self.subtitle)
        root.addSpacing(10)
        root.addWidget(separator())
        root.addSpacing(10)
        head = QHBoxLayout()
        head.addWidget(label("Параметры", "SectionTitle"))
        head.addStretch(1)
        self.adv_label = label("Расширенный", "MutedSmall")
        self.adv_toggle = Toggle()
        self.adv_toggle.setToolTip("Показать дополнительные параметры оболочки и крепления")
        self.adv_toggle.setAccessibleName("Расширенный режим")
        self.adv_toggle.setChecked(advanced)
        self.adv_toggle.toggled.connect(self._on_advanced)
        head.addWidget(self.adv_label)
        head.addSpacing(6)
        head.addWidget(self.adv_toggle)
        root.addLayout(head)
        root.addSpacing(8)

        content = QWidget()
        grid = QGridLayout(content)
        grid.setContentsMargins(0, 0, 4, 0)
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(4)
        grid.setColumnStretch(0, 1)
        self.rows: Dict[str, ParamRow] = {}
        row = 0
        for p in catalog.basic():
            self.rows[p.id] = ParamRow(grid, row, p.id, p.label, p.unit, self, p.min, p.max)
            grid.setRowMinimumHeight(row * 2, 50)
            grid.setRowMinimumHeight(row * 2 + 1, 10)      # зазор между параметрами / место для ошибки
            row += 1
        # Дополнительные — только в расширенном режиме
        self.adv_title = label("Дополнительные параметры оболочки и крепления", "SubSection", wrap=True)
        grid.addWidget(self.adv_title, row * 2, 0, 1, 3)
        self._adv_title_row = row * 2
        row += 1
        self._adv_rows = []
        for p in catalog.advanced():
            self.rows[p.id] = ParamRow(grid, row, p.id, p.label, p.unit, self, p.min, p.max)
            self._adv_rows.append((self.rows[p.id], row))
            row += 1
        self._grid = grid
        grid.setRowStretch(row * 2, 1)                      # лишнее место — вниз, а не между строками
        self._apply_advanced(advanced)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setWidget(content)
        root.addWidget(scroll, 1)

        root.addSpacing(6)
        self.fit = FitBanner()
        self.fit.showRequested.connect(self.showFitRequested)
        root.addWidget(self.fit)
        root.addSpacing(6)
        root.addWidget(separator())
        root.addSpacing(6)
        root.addWidget(label("«Не подтверждено» — значение по умолчанию: подтвердите его или введите своё",
                             "MutedSmall", wrap=True))
        root.addSpacing(12)
        self.save_btn = button("Сохранить проект", "Outline", self.saveRequested.emit)
        self.save_btn.setToolTip("Сохранить проект (Ctrl+S)")
        self.export_btn = button("Выгрузить G-code", "Dark", self.exportRequested.emit)
        self.export_btn.setToolTip("Выгрузить для печати (Ctrl+E)")
        root.addWidget(self.save_btn)
        root.addSpacing(8)
        root.addWidget(self.export_btn)

    def _on_advanced(self, on: bool) -> None:
        self._apply_advanced(on)
        self.advancedToggled.emit(on)

    def _apply_advanced(self, on: bool) -> None:
        self.adv_title.setVisible(on and bool(self._adv_rows))
        self._grid.setRowMinimumHeight(self._adv_title_row, 34 if on else 0)
        for r, i in self._adv_rows:
            r.set_visible(on)
            self._grid.setRowMinimumHeight(i * 2, 50 if on else 0)
            self._grid.setRowMinimumHeight(i * 2 + 1, 10 if on else 0)

    def show_advanced(self) -> None:
        """Открыть расширенный режим (например, если ошибка в дополнительном параметре)."""
        if not self.adv_toggle.isChecked():
            self.adv_toggle.setChecked(True)

    def set_fit(self, title: str, text: str = "") -> None:
        """Пустой title — всё помещается, плашка скрыта."""
        self.fit.set_fit(title, text)

    def load(self, session: ProjectSession) -> None:
        self.patient.setText(session.patient_name)
        self.patient.setToolTip(session.notes or "")
        self.refresh(session, update_text=True)

    def refresh(self, session: ProjectSession, update_text: bool = False) -> None:
        for pid, row in self.rows.items():
            st = session.states[pid]
            if update_text:
                row.field.set_text(st.text)
            row.field.set_state(default=not st.confirmed, error=bool(st.error))
            row.sub.setVisible(not st.confirmed)
            row.error_text.setText(st.error or "")
            row.error.setVisible(row._visible and bool(st.error))
            if st.error and not row._visible:
                self.show_advanced()

    def set_help_active(self, pid: str, on: bool) -> None:
        set_prop(self.rows[pid].help, "active", on)
