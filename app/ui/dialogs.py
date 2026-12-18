# -*- coding: utf-8 -*-
"""Модальные окна: новый проект, открытие проекта, подсказка замера,
обучение, настройки."""
from __future__ import annotations

from typing import List, Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QStandardItem, QStandardItemModel
from PySide6.QtWidgets import (
    QAbstractItemView, QFileDialog, QGridLayout, QHBoxLayout, QHeaderView, QLineEdit,
    QPlainTextEdit, QTableView, QVBoxLayout,
)

from app.core.params import ParamCatalog, ParamDef
from app.core.repository import ProjectRecord, ProjectRepository
from app.paths import database_path, logs_dir
from app.ui import icons
from app.ui.measure_diagram import MeasureDiagram
from app.ui.palette import C
from app.ui.widgets import OverlayDialog, button, label, separator, set_prop


class NewProjectDialog(OverlayDialog):
    def __init__(self, parent):
        super().__init__(parent, "Новый проект", "Введите информацию о пациенте и протезе", width=500)
        self.content.addWidget(label("ФИО пациента", "FieldLabel"))
        self.name = QLineEdit()
        self.name.setPlaceholderText("Введите фамилию, имя и отчество")
        self.name.setMaxLength(200)
        self.content.addWidget(self.name)
        self.name_error = label("", "ParamError")
        self.name_error.hide()
        self.content.addWidget(self.name_error)
        self.content.addSpacing(4)
        self.content.addWidget(label("Данные о протезе", "FieldLabel"))
        self.notes = QPlainTextEdit()
        self.notes.setPlaceholderText("Укажите модель и особенности протеза")
        self.notes.setFixedHeight(76)
        self.content.addWidget(self.notes)

        self.footer.addStretch(1)
        self.footer.addWidget(button("Отмена", "Secondary", self.reject))
        create = button("Создать проект", "Primary", self._create)
        create.setDefault(True)
        self.footer.addWidget(create)
        self.name.textEdited.connect(lambda _: self._error(""))
        self.name.returnPressed.connect(self._create)
        self.name.setFocus()

    def _error(self, text: str):
        self.name_error.setText(text)
        self.name_error.setVisible(bool(text))
        set_prop(self.name, "error", bool(text))

    def _create(self):
        if len(" ".join(self.name.text().split())) < 2:
            self._error("Введите ФИО пациента")
            self.name.setFocus()
            return
        self.accept()

    def values(self) -> tuple:
        return " ".join(self.name.text().split()), self.notes.toPlainText().strip()


class OpenProjectDialog(OverlayDialog):
    def __init__(self, parent, repo: ProjectRepository):
        super().__init__(parent, "Открыть проект", "Выберите сохранённый проект", width=620)
        self.repo = repo
        self.records: List[ProjectRecord] = []

        self.search = QLineEdit()
        self.search.setPlaceholderText("Поиск по ФИО")
        self.search.addAction(icons.icon(icons.SEARCH, 16, C.MUTED), QLineEdit.LeadingPosition)
        self.search.setClearButtonEnabled(True)
        self.content.addWidget(self.search)

        self.model = QStandardItemModel(0, 2, self)
        self.model.setHorizontalHeaderLabels(["ФИО пациента", "Дата создания"])
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().hide()
        self.table.setShowGrid(False)
        self.table.setFocusPolicy(Qt.StrongFocus)
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.Stretch)
        hh.setSectionResizeMode(1, QHeaderView.Fixed)
        hh.resizeSection(1, 150)
        hh.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        hh.setHighlightSections(False)
        self.table.verticalHeader().setDefaultSectionSize(38)
        self.table.setFixedHeight(42 + 7 * 38 + 2)
        self.content.addWidget(self.table)
        self.empty = label("Сохранённых проектов пока нет", "Muted")
        self.empty.setAlignment(Qt.AlignCenter)
        self.content.addWidget(self.empty)

        self.status = label("", "Muted")
        self.footer.addWidget(self.status)
        self.footer.addStretch(1)
        self.footer.addWidget(button("Отмена", "Secondary", self.reject))
        self.open_btn = button("Открыть проект", "Primary", self.accept)
        self.footer.addWidget(self.open_btn)

        self.search.textChanged.connect(self._reload)
        self.table.doubleClicked.connect(lambda _: self.accept())
        self.table.selectionModel().selectionChanged.connect(lambda *_: self._update_status())
        self._reload()

    def _reload(self):
        self.records = self.repo.list(self.search.text())
        self.model.removeRows(0, self.model.rowCount())
        for rec in self.records:
            name = QStandardItem(rec.patient_name)
            date = QStandardItem(rec.created_at.strftime("%d.%m.%Y"))
            name.setToolTip(rec.notes or rec.patient_name)
            self.model.appendRow([name, date])
        has_any = bool(self.records)
        self.table.setVisible(has_any or bool(self.search.text()))
        self.empty.setVisible(not has_any)
        if self.search.text() and not has_any:
            self.empty.setText("Ничего не найдено")
        if has_any:
            self.table.selectRow(0)
        self._update_status()

    def _update_status(self):
        rows = self.table.selectionModel().selectedRows()
        self.status.setText("Выбран 1 проект" if rows else f"Проектов: {len(self.records)}")
        self.open_btn.setEnabled(bool(rows))

    def selected(self) -> Optional[ProjectRecord]:
        rows = self.table.selectionModel().selectedRows()
        return self.records[rows[0].row()] if rows else None


class HintDialog(OverlayDialog):
    def __init__(self, parent, param: ParamDef):
        super().__init__(parent, param.label, param.hint.subtitle, width=640)
        row = QHBoxLayout()
        row.setSpacing(18)
        diagram = MeasureDiagram(param)
        diagram.setFixedSize(250, 300)
        row.addWidget(diagram)
        row.addWidget(separator(vertical=True))
        text = QVBoxLayout()
        text.setSpacing(8)
        text.addWidget(label("Место замера" if param.level or param.measure == "height" else "Что это",
                             "HintHeading"))
        text.addWidget(label(param.hint.place, "HintText", wrap=True))
        text.addSpacing(8)
        text.addWidget(label("Как измерить" if param.level or param.measure == "height" else "Как заполнить",
                             "HintHeading"))
        text.addWidget(label(param.hint.how, "HintText", wrap=True))
        text.addStretch(1)
        row.addLayout(text, 1)
        self.content.addLayout(row)
        self.footer.addWidget(label(f"Единица измерения — {param.unit}", "Muted"))
        self.footer.addStretch(1)
        close = button("Закрыть", "Primary", self.accept)
        close.setMinimumWidth(190)
        self.footer.addWidget(close)


class GuideDialog(OverlayDialog):
    """Короткая инструкция по работе с программой."""
    hintRequested = Signal(str)

    STEPS = [
        ("Создайте проект", "Нажмите «Новый проект» и укажите ФИО пациента."),
        ("Снимите замеры", "Нажмите «?» рядом с полем — там показано, где и как измерить."),
        ("Введите значения", "Пометка «не подтверждено» — значение по умолчанию. Введите своё или нажмите Enter в поле, чтобы подтвердить. Под названием — допустимый диапазон."),
        ("Проверьте модель", "Модель справа обновляется сама: сначала черновой вид, через секунду — точный. Если крепление не помещается, нажмите «Показать место»."),
        ("Сохраните и выгрузите", "«Сохранить проект» (Ctrl+S) — в базу. «Выгрузить G-code» (Ctrl+E) — файл для печати."),
    ]

    def __init__(self, parent, catalog: ParamCatalog):
        super().__init__(parent, "Обучение и подсказки", "Как работать с программой", width=600)
        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(10)
        for i, (title, text) in enumerate(self.STEPS):
            num = label(str(i + 1), "StepNum")
            num.setAlignment(Qt.AlignCenter)
            num.setFixedSize(26, 26)
            grid.addWidget(num, i, 0, Qt.AlignTop)
            box = QVBoxLayout()
            box.setSpacing(1)
            box.addWidget(label(title, "FieldLabel"))
            box.addWidget(label(text, "HintText", wrap=True))
            grid.addLayout(box, i, 1)
        self.content.addLayout(grid)
        self.content.addSpacing(6)
        self.content.addWidget(label("Подсказки по замерам", "HintHeading"))
        hints = QGridLayout()
        hints.setSpacing(8)
        for i, p in enumerate(catalog.params):
            b = button(p.label, "Ghost")
            b.clicked.connect(lambda _=False, pid=p.id: self.hintRequested.emit(pid))
            hints.addWidget(b, i // 2, i % 2)
        self.content.addLayout(hints)
        self.footer.addStretch(1)
        self.footer.addWidget(button("Закрыть", "Primary", self.accept))


class SettingsDialog(OverlayDialog):
    """Технические настройки: путь к Blender, слайсер, где лежат данные."""
    restartEngine = Signal()

    def __init__(self, parent, settings: dict, engine_status: str):
        super().__init__(parent, "Настройки", "Технические параметры программы", width=620)
        self.settings = dict(settings)

        self.content.addWidget(label("Модуль расчёта формы", "FieldLabel"))
        self.content.addWidget(label(engine_status, "HintText", wrap=True))
        self.blender = self._path_row("Blender 5.x (необязательно, для разработчиков)", "blender_path",
                                      "Программы (*.exe);;Все файлы (*)")
        self.content.addWidget(separator())
        self.content.addWidget(label("Слайсер", "FieldLabel"))
        self.slicer = self._path_row("Программа-слайсер (PrusaSlicer / OrcaSlicer)", "slicer_path",
                                     "Программы (*.exe);;Все файлы (*)")
        self.profile = self._path_row("Профиль печати (.ini)", "slicer_profile", "Профиль (*.ini);;Все файлы (*)")
        self.content.addWidget(separator())
        self.content.addWidget(label(f"База проектов: {database_path()}", "MutedSmall", wrap=True))
        self.content.addWidget(label(f"Журналы: {logs_dir()}", "MutedSmall", wrap=True))

        restart = button("Перезапустить модуль расчёта", "Ghost", self.restartEngine.emit)
        self.footer.addWidget(restart)
        self.footer.addStretch(1)
        self.footer.addWidget(button("Отмена", "Secondary", self.reject))
        self.footer.addWidget(button("Сохранить", "Primary", self.accept))

    def _path_row(self, caption: str, key: str, filt: str) -> QLineEdit:
        self.content.addWidget(label(caption, "MutedSmall"))
        row = QHBoxLayout()
        edit = QLineEdit(self.settings.get(key, ""))
        edit.setPlaceholderText("Не задано")
        row.addWidget(edit, 1)

        def choose():
            path, _ = QFileDialog.getOpenFileName(self, caption, edit.text(), filt)
            if path:
                edit.setText(path)
        row.addWidget(button("Выбрать…", "Ghost", choose))
        row.addWidget(button("Очистить", "Ghost", edit.clear))
        self.content.addLayout(row)
        edit.textChanged.connect(lambda t, k=key: self.settings.__setitem__(k, t.strip()))
        return edit
