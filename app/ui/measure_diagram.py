# -*- coding: utf-8 -*-
"""Рисунок к подсказке «?»: SVG или фото из params.json → hint.image.

Рисунки лежат в assets/hints, их делает scripts/dev/build_hints.py.
"""
from __future__ import annotations

import logging
from typing import Optional

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QWidget

from app.core.params import ParamDef
from app.paths import resource
from app.ui.theme import C

log = logging.getLogger("hint")

SIZE = (320, 360)      # размер рисунков, показываем без масштаба


class MeasureDiagram(QWidget):
    def __init__(self, param: ParamDef, parent=None):
        super().__init__(parent)
        self.svg: Optional[QSvgRenderer] = None
        self.photo: Optional[QPixmap] = None
        path = resource(param.hint.image) if param.hint.image else None
        if path is not None and path.is_file():
            if path.suffix.lower() == ".svg":
                svg = QSvgRenderer(str(path), self)
                svg.setAspectRatioMode(Qt.KeepAspectRatio)
                self.svg = svg if svg.isValid() else None
            else:
                pm = QPixmap(str(path))
                self.photo = None if pm.isNull() else pm
        if self.svg is None and self.photo is None:
            log.warning("Нет рисунка подсказки для %s: %s", param.id, param.hint.image)
        self.setFixedSize(*SIZE)
        self.setAccessibleName(f"{param.label}. {param.hint.place}")

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        r = QRectF(self.rect())
        card = QPainterPath()
        card.addRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), 12, 12)
        p.fillPath(card, QColor("white"))
        p.save()
        p.setClipPath(card)
        if self.svg is not None:
            self.svg.render(p, r)
        elif self.photo is not None:
            size = self.photo.size().scaled(self.size(), Qt.KeepAspectRatioByExpanding)
            p.drawPixmap(QRectF((r.width() - size.width()) / 2, (r.height() - size.height()) / 2,
                                size.width(), size.height()), self.photo, QRectF(self.photo.rect()))
        p.restore()
        p.setPen(QPen(QColor(C.LINE), 1))
        p.drawPath(card)
