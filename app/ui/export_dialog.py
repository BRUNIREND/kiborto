# -*- coding: utf-8 -*-
"""Окно выгрузки: этапы «Подготовка модели» → «Обработка в слайсере» → «Сохранение файла»."""
from __future__ import annotations

import logging
import re
import shutil
import tempfile
import threading
from pathlib import Path
from typing import Optional

import numpy as np
from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtWidgets import QFileDialog, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from app.core.mesh_io import write_stl
from app.export import slicer
from app.ui import icons
from app.ui.theme import C
from app.ui.widgets import OverlayDialog, Spinner, button, label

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
    sliced = Signal(object, str)        # путь или None, ошибка


class ExportDialog(OverlayDialog):
    """Управляется редактором: start() → on_mesh()/on_error() от движка."""

    def __init__(self, parent, patient_name: str, unit_scale: float, settings: dict):
        super().__init__(parent, "Выгрузка G-code", "Подготовка файла для печати", width=560, closable=False)
        self.patient_name = patient_name
        self.unit_scale = unit_scale
        self.settings = settings
        self.seq: Optional[int] = None
        self._tmp = Path(tempfile.mkdtemp(prefix="kiborto_export_"))
        self._stl: Optional[Path] = None
        self._result: Optional[Path] = None

        self.stages = [StageRow("Подготовка модели"), StageRow("Обработка в слайсере"),
                       StageRow("Сохранение файла")]
        for s in self.stages:
            self.content.addWidget(s)
        self.message = label("", "HintText", wrap=True)
        self.message.hide()
        self.content.addWidget(self.message)

        self.footer.addStretch(1)
        self.close_btn = button("Отмена", "Secondary", self._cancel)
        self.footer.addWidget(self.close_btn)
        self._relay = _Relay()
        self._relay.sliced.connect(self._on_sliced)
        self._finished = False

    # ── этапы ─────────────────────────────────────────────────────────
    def begin(self, seq: int) -> None:
        self.seq = seq
        self.stages[0].set(ACTIVE, "Расчёт модели в полном качестве")

    def on_mesh(self, vertices: np.ndarray, triangles: np.ndarray) -> None:
        try:
            self._stl = self._tmp / "shell.stl"
            write_stl(self._stl, vertices, triangles, scale=1.0 / self.unit_scale)
        except Exception as exc:
            log.exception("Ошибка записи STL")
            self._fail(0, f"Не удалось подготовить модель: {exc}")
            return
        self.stages[0].set(DONE, f"{len(triangles):,} треугольников".replace(",", " "))
        if slicer.is_configured(self.settings):
            self.stages[1].set(ACTIVE, "Обычно это занимает до минуты")
            threading.Thread(target=self._run_slicer, daemon=True).start()
        else:
            self.stages[1].set(WARN, "Слайсер ещё не настроен — сохраним модель в STL")
            self._save(self._stl, "stl")

    def on_error(self, message: str) -> None:
        self._fail(0, message)

    def _run_slicer(self):
        out = self._tmp / "shell.gcode"
        try:
            slicer.slice_to_gcode(self.settings, [self._stl], out)
            self._relay.sliced.emit(out, "")
        except Exception as exc:
            self._relay.sliced.emit(None, str(exc))

    def _on_sliced(self, path, error: str):
        if path is None:
            self._fail(1, error)
            return
        self.stages[1].set(DONE)
        self._save(Path(path), "gcode")

    def _save(self, source: Path, ext: str):
        self.stages[2].set(ACTIVE, "Выберите, куда сохранить файл")
        safe = re.sub(r'[\\/:*?"<>|]+', "", self.patient_name).strip() or "оболочка"
        filters = "G-code (*.gcode)" if ext == "gcode" else "3D-модель STL (*.stl)"
        target, _ = QFileDialog.getSaveFileName(self, "Сохранить файл", f"{safe} — оболочка.{ext}", filters)
        if not target:
            self.stages[2].set(PENDING, "Сохранение отменено")
            self._finish("Файл не сохранён. Проект остаётся открытым — выгрузку можно повторить.")
            return
        try:
            if not target.lower().endswith("." + ext):
                target += "." + ext
            shutil.copyfile(source, target)
        except OSError as exc:
            self._fail(2, f"Не удалось сохранить файл: {exc}")
            return
        self._result = Path(target)
        self.stages[2].set(DONE, str(self._result))
        self._finish("Готово. Файл сохранён." if ext == "gcode" else
                     "Готово. Модель сохранена в STL — её можно открыть в слайсере вручную.")

    def _fail(self, stage: int, message: str):
        self.stages[stage].set(FAILED)
        self._finish(message, error=True)

    def _finish(self, message: str, error: bool = False):
        self._finished = True
        self.message.setText(message)
        self.message.setStyleSheet(f"color: {C.ERROR if error else C.TEXT};")
        self.message.show()
        self.close_btn.setText("Готово" if not error else "Закрыть")
        self.close_btn.setObjectName("Primary")
        self.close_btn.style().unpolish(self.close_btn)
        self.close_btn.style().polish(self.close_btn)

    def _cancel(self):
        self.force_close()

    def done(self, r):  # noqa: D401 — чистим временные файлы при любом закрытии
        shutil.rmtree(self._tmp, ignore_errors=True)
        super().done(r)
