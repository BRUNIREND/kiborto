# -*- coding: utf-8 -*-
"""Окно выгрузки 3MF: выбор принтера → подготовка модели → проверка под принтер → сохранение."""
from __future__ import annotations

import logging
import re
import shutil
import tempfile
import threading
from pathlib import Path
from typing import Callable, List, Optional

import numpy as np
from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtWidgets import QComboBox, QFileDialog, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from app.core import assembly, settings as settings_store
from app.export import print_profiles
from app.export.threemf import build_objects, check_printer, write_3mf
from app.ui import icons
from app.ui.theme import C
from app.ui.widgets import OverlayDialog, Spinner, Toggle, button, label

log = logging.getLogger("export")

PENDING, ACTIVE, DONE, WARN, FAILED = range(5)


class StageRow(QWidget):
    def __init__(self, text: str):
        super().__init__()
        self.setObjectName("StageRow")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 4, 0, 4)
        lay.setSpacing(12)
        self.icon = QLabel()
        self.icon.setFixedSize(20, 20)
        self.spinner = Spinner(18)
        self.text = label(text)
        self.note = label("", "MutedSmall", wrap=True)
        self.note.setTextInteractionFlags(Qt.TextSelectableByMouse)
        lay.addWidget(self.icon, 0, Qt.AlignTop)
        lay.addWidget(self.spinner, 0, Qt.AlignTop)
        col = QVBoxLayout()
        col.setSpacing(2)
        col.addWidget(self.text)
        col.addWidget(self.note)
        lay.addLayout(col, 1)
        self.set(PENDING)

    def set(self, state: int, note: str = ""):
        self.spinner.setVisible(state == ACTIVE)
        self.icon.setVisible(state != ACTIVE)
        body, color = {
            PENDING: (icons.DOT, "#C3C8E3"), DONE: (icons.CHECK, C.SUCCESS),
            WARN: (icons.WARN, C.WARNING), FAILED: (icons.CLOSE, C.ERROR),
        }.get(state, (icons.DOT, C.ACCENT))
        self.icon.setPixmap(icons.render(icons._stroke(body, 20, color, 2.2), 20, 20))
        self.text.setStyleSheet(f"color: {C.MUTED if state == PENDING else C.TEXT};")
        self.note.setText(note)
        self.note.setVisible(bool(note))


class _Relay(QObject):
    written = Signal(object, object, str)        # путь или None, замечания, ошибка


class ExportDialog(OverlayDialog):
    """Сначала врач выбирает принтер, потом start() запрашивает модель, on_mesh()/on_error() — от движка."""

    def __init__(self, parent, patient_name: str, engine_cfg, settings: dict, request: Callable[[], int]):
        super().__init__(parent, "Выгрузка 3MF", "Файл для печати", width=580, closable=False)
        self.patient_name = patient_name
        self.engine_cfg = engine_cfg
        self.settings = settings
        self._request = request
        self.seq: Optional[int] = None
        self._tmp = Path(tempfile.mkdtemp(prefix="kiborto_export_"))
        self._file: Optional[Path] = None
        self._result: Optional[Path] = None
        self._finished = False
        self._relay = _Relay()
        self._relay.written.connect(self._on_written)

        # ── шаг 1: что и для какого принтера ──
        self.options = QWidget()
        opt = QVBoxLayout(self.options)
        opt.setContentsMargins(0, 0, 0, 0)
        opt.setSpacing(8)
        opt.addWidget(label("Принтер и слайсер", "FieldLabel"))
        row = QHBoxLayout()
        self.combo = QComboBox()
        self.combo.setAccessibleName("Принтер и слайсер")
        self.combo.currentIndexChanged.connect(self._show_profile)
        row.addWidget(self.combo, 1)
        add = button("Добавить…", "Ghost", self._add_profile)
        add.setToolTip("Выберите проект 3MF, сохранённый в OrcaSlicer или Bambu Studio: "
                       "из него возьмутся принтер, материалы и настройки печати")
        row.addWidget(add)
        opt.addLayout(row)
        self.profile_note = label("", "MutedSmall", wrap=True)
        opt.addWidget(self.profile_note)
        self.add_error = label("", "ParamError", wrap=True)
        self.add_error.hide()
        opt.addWidget(self.add_error)
        opt.addSpacing(6)
        mount_row = QHBoxLayout()
        self.mount = Toggle()
        self.mount.setAccessibleName("Добавить детали крепления")
        self.mount.setChecked(bool(settings.get("export_mount", True)))
        texts = QVBoxLayout()
        texts.setSpacing(0)
        texts.addWidget(label("Добавить детали крепления", "ParamLabel"))
        texts.addWidget(label("Крепление из PETG и четыре вставки из TPU — на отдельных столах", "MutedSmall", wrap=True))
        mount_row.addLayout(texts, 1)
        mount_row.addWidget(self.mount, 0, Qt.AlignVCenter)
        opt.addLayout(mount_row)
        self.content.addWidget(self.options)

        # ── шаг 2: этапы ──
        self.stages = [StageRow("Подготовка модели"), StageRow("Проверка под принтер"), StageRow("Сохранение файла")]
        for s in self.stages:
            s.hide()
            self.content.addWidget(s)
        self.message = label("", "HintText", wrap=True)
        self.message.hide()
        self.content.addWidget(self.message)

        self._assembly = assembly.load()
        self.assembly_btn = button("Как собрать", "Ghost", self._show_assembly)
        self.assembly_btn.hide()
        self.footer.addWidget(self.assembly_btn)
        self.footer.addStretch(1)
        self.close_btn = button("Отмена", "Secondary", self.force_close)
        self.footer.addWidget(self.close_btn)
        self.go_btn = button("Выгрузить", "Primary", self.start)
        self.go_btn.setDefault(True)
        self.footer.addWidget(self.go_btn)
        self._reload(settings.get("print_profile", ""))

    # ── выбор принтера ────────────────────────────────────────────────
    def _reload(self, selected: str) -> None:
        self.profiles = print_profiles.load_all()
        self.combo.blockSignals(True)
        self.combo.clear()
        self.combo.addItems([p.title for p in self.profiles])
        self.combo.setCurrentIndex(next((i for i, p in enumerate(self.profiles) if p.id == selected), 0))
        self.combo.blockSignals(False)
        self._show_profile()

    @property
    def profile(self) -> print_profiles.PrintProfile:
        return self.profiles[max(self.combo.currentIndex(), 0)]

    def _show_profile(self, *_):
        self.profile_note.setText(self.profile.describe())

    def _add_profile(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Проект из слайсера", "", "Проект 3MF (*.3mf)")
        if not path:
            return
        try:
            added = print_profiles.import_project(path)
        except (print_profiles.ProfileError, OSError) as exc:
            self.add_error.setText(str(exc))
            self.add_error.show()
            return
        self.add_error.hide()
        self._reload(added.id)

    # ── этапы ─────────────────────────────────────────────────────────
    def start(self) -> None:
        self.settings["print_profile"] = self.profile.id
        self.settings["export_mount"] = self.mount.isChecked()
        try:
            settings_store.save(self.settings)
        except OSError:
            log.exception("Не удалось сохранить выбор принтера")
        self._chosen, self._with_mount = self.profile, self.mount.isChecked()
        self.options.hide()
        self.go_btn.hide()
        for s in self.stages:
            s.show()
        self.stages[0].set(ACTIVE, "Расчёт модели в полном качестве")
        self.seq = self._request()

    def on_mesh(self, vertices: np.ndarray, triangles: np.ndarray, meta: dict) -> None:
        threading.Thread(target=self._write, args=(vertices, triangles, meta), daemon=True).start()

    def _write(self, vertices, triangles, meta):
        try:
            objects = build_objects(vertices, triangles, meta, self.engine_cfg.print_spec,
                                    1.0 / self.engine_cfg.unit_scale, self._with_mount)
            path = self._tmp / "model.3mf"
            write_3mf(path, objects, self._chosen)
            self._relay.written.emit(path, check_printer(objects, self._chosen), "")
        except Exception as exc:
            log.exception("Ошибка записи 3MF")
            self._relay.written.emit(None, [], f"Не удалось подготовить файл: {exc}")

    def on_error(self, message: str) -> None:
        self._fail(0, message)

    def _on_written(self, path, problems: List[str], error: str):
        if self._finished:
            return
        if path is None:
            self._fail(0, error)
            return
        self._file = Path(path)
        self.stages[0].set(DONE)
        if problems:
            self.stages[1].set(WARN, "\n".join(problems))
            self.go_btn.setText("Всё равно сохранить")
            self.go_btn.clicked.disconnect()
            self.go_btn.clicked.connect(self._save_anyway)
            self.go_btn.show()
            return
        self.stages[1].set(DONE, "Без проверки: принтер выбирают в слайсере" if self._chosen.universal else
                           f"Всё помещается: {self._chosen.title}")
        self._save()

    def _save_anyway(self):
        self.go_btn.hide()
        self._save()

    def _save(self):
        self.stages[2].set(ACTIVE, "Выберите, куда сохранить файл")
        safe = re.sub(r'[\\/:*?"<>|]+', "", self.patient_name).strip() or "оболочка"
        target, _ = QFileDialog.getSaveFileName(self, "Сохранить файл", f"{safe} — оболочка.3mf", "Файл печати 3MF (*.3mf)")
        if not target:
            self.stages[2].set(PENDING, "Сохранение отменено")
            self._finish("Файл не сохранён. Проект остаётся открытым — выгрузку можно повторить.")
            return
        try:
            if not target.lower().endswith(".3mf"):
                target += ".3mf"
            shutil.copyfile(self._file, target)
        except OSError as exc:
            self._fail(2, f"Не удалось сохранить файл: {exc}")
            return
        self._result = Path(target)
        self.stages[2].set(DONE, str(self._result))
        self._finish("Готово. Откройте файл в слайсере, проверьте раскладку и запустите печать.")

    def _fail(self, stage: int, message: str):
        self.stages[stage].set(FAILED)
        self._finish(message, error=True)

    def _finish(self, message: str, error: bool = False):
        self._finished = True
        self.message.setText(message)
        self.message.setStyleSheet(f"color: {C.ERROR if error else C.TEXT};")
        self.message.show()
        self.go_btn.hide()
        self.assembly_btn.setVisible(self._result is not None and bool(self._assembly.steps))
        self.close_btn.setText("Готово" if not error else "Закрыть")
        self.close_btn.setObjectName("Primary")
        self.close_btn.style().unpolish(self.close_btn)
        self.close_btn.style().polish(self.close_btn)

    def _show_assembly(self) -> None:
        from app.ui.dialogs import AssemblyDialog
        AssemblyDialog(self, self._assembly).exec()

    def done(self, r):  # noqa: D401 — чистим временные файлы при любом закрытии
        self._finished = True
        shutil.rmtree(self._tmp, ignore_errors=True)
        super().done(r)
