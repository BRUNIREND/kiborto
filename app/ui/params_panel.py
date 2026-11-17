# -*- coding: utf-8 -*-
"""Левая панель редактора: пациент, параметры, сохранение и выгрузка."""
from __future__ import annotations

from typing import Dict

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QGridLayout, QScrollArea, QToolButton, QVBoxLayout, QWidget

from app.core.params import ParamCatalog
from app.core.session import ProjectSession
from app.ui.widgets import Card, NumberField, button, label, separator, set_prop


class ParamRow:
    def __init__(self, grid: QGridLayout, row: int, pid: str, text: str, unit: str, panel: "ParamsPanel"):
        self.pid = pid
        self.title = label(text, "ParamLabel", wrap=True)
        self.sub = label("По умолчанию", "ParamSub")
        box = QVBoxLayout()
        box.setSpacing(0)
        box.setContentsMargins(0, 0, 0, 0)
        box.addWidget(self.title)
        box.addWidget(self.sub)
        holder = QWidget()
        holder.setLayout(box)
        self.field = NumberField(unit)
        self.help = QToolButton()
        self.help.setObjectName("HelpButton")
        self.help.setText("?")
        self.help.setCursor(Qt.PointingHandCursor)
        self.help.setToolTip("Как выполнить замер")
        self.error = label("", "ParamError", wrap=True)
        self.error.hide()
        grid.addWidget(holder, row * 2, 0)
        grid.addWidget(self.field, row * 2, 1)
        grid.addWidget(self.help, row * 2, 2)
        grid.addWidget(self.error, row * 2 + 1, 0, 1, 3)

        self.field.textEdited.connect(lambda t: panel.paramEdited.emit(pid, t))
        self.field.committed.connect(lambda: panel.paramCommitted.emit(pid))
        self.help.clicked.connect(lambda: panel.helpRequested.emit(pid))


class ParamsPanel(Card):
    paramEdited = Signal(str, str)
    paramCommitted = Signal(str)
    helpRequested = Signal(str)
    saveRequested = Signal()
    exportRequested = Signal()

    def __init__(self, catalog: ParamCatalog, parent=None):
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
        root.addWidget(label("Параметры", "SectionTitle"))
        root.addSpacing(8)

        content = QWidget()
        grid = QGridLayout(content)
        grid.setContentsMargins(0, 0, 4, 0)
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(4)
        grid.setColumnStretch(0, 1)
        self.rows: Dict[str, ParamRow] = {}
        for i, p in enumerate(catalog.params):
            self.rows[p.id] = ParamRow(grid, i, p.id, p.label, p.unit, self)
            grid.setRowMinimumHeight(i * 2, 50)
            grid.setRowMinimumHeight(i * 2 + 1, 10)       # зазор между параметрами / место для ошибки
        grid.setRowStretch(len(catalog.params) * 2, 1)    # лишнее место — вниз, а не между строками
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setWidget(content)
        root.addWidget(scroll, 1)

        root.addSpacing(6)
        root.addWidget(separator())
        root.addSpacing(6)
        root.addWidget(label("Серым показаны значения по умолчанию — подтвердите или введите свои",
                             "MutedSmall", wrap=True))
        root.addSpacing(12)
        self.save_btn = button("Сохранить проект", "Outline", self.saveRequested.emit)
        self.export_btn = button("Выгрузить G-code", "Dark", self.exportRequested.emit)
        root.addWidget(self.save_btn)
        root.addSpacing(8)
        root.addWidget(self.export_btn)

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
            row.error.setText(st.error or "")
            row.error.setVisible(bool(st.error))

    def set_help_active(self, pid: str, on: bool) -> None:
        set_prop(self.rows[pid].help, "active", on)
