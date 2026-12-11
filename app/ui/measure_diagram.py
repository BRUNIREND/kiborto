# -*- coding: utf-8 -*-
"""Схема места замера для подсказки: голень сбоку и отмеченный уровень.

Временная векторная схема. Когда появятся фотографии от ортопеда, путь к ним
прописывается в params.json → hint.image, и подсказка покажет фото.
"""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QSizePolicy, QWidget

from app.core.params import ParamDef
from app.paths import resource
from app.ui.theme import C

# Координаты в системе 300×370
_LEVELS = {1: (262, 121, 170), 2: (206, 109, 167), 3: (138, 93, 167), 4: (62, 104, 168)}
_KNEE_Y = 22
_FLOOR_Y = 350


def _leg_path() -> QPainterPath:
    p = QPainterPath(QPointF(122, 8))
    p.cubicTo(96, 60, 86, 108, 95, 150)
    p.cubicTo(105, 200, 118, 240, 121, 280)
    p.cubicTo(122, 300, 118, 318, 112, 330)
    p.cubicTo(106, 344, 118, 349, 140, 349)
    p.lineTo(248, 349)
    p.cubicTo(264, 349, 264, 331, 249, 323)
    p.cubicTo(216, 306, 191, 293, 176, 273)
    p.cubicTo(168, 232, 166, 140, 168, 62)
    p.cubicTo(169, 40, 171, 22, 174, 8)
    return p


class MeasureDiagram(QWidget):
    def __init__(self, param: ParamDef, parent=None):
        super().__init__(parent)
        self.param = param
        self.photo: Optional[QPixmap] = None
        if param.hint.image:
            path = resource(param.hint.image)
            if path.exists():
                pm = QPixmap(str(path))
                self.photo = None if pm.isNull() else pm
        self.setMinimumSize(190, 240)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect())
        bg = QPainterPath()
        bg.addRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), 12, 12)
        p.fillPath(bg, QColor("white"))
        p.setPen(QPen(QColor(C.LINE), 1))
        p.drawPath(bg)

        if self.photo is not None:
            p.setClipPath(bg)
            scaled = self.photo.scaled(self.size(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            p.drawPixmap(int((self.width() - scaled.width()) / 2), int((self.height() - scaled.height()) / 2), scaled)
            return

        # вписываем схему 300×370 с полями
        scale = min((r.width() - 24) / 300, (r.height() - 24) / 370)
        ox = r.left() + (r.width() - 300 * scale) / 2
        oy = r.top() + (r.height() - 370 * scale) / 2
        p.translate(ox, oy)
        p.scale(scale, scale)

        # пол
        p.setPen(QPen(QColor(C.GRID), 2))
        p.drawLine(QPointF(40, _FLOOR_Y + 2), QPointF(280, _FLOOR_Y + 2))

        leg = _leg_path()
        grad = QLinearGradient(90, 0, 180, 0)
        grad.setColorAt(0, QColor("#E7EAF7"))
        grad.setColorAt(1, QColor("#F4F5FB"))
        p.fillPath(leg, QBrush(grad))
        p.setPen(QPen(QColor("#A7B1DA"), 2))
        p.drawPath(leg)

        accent = QColor(C.ACCENT)
        font = QFont(self.font())
        font.setPixelSize(15)
        font.setBold(True)
        p.setFont(font)

        if self.param.level:
            for lvl, (y, x0, x1) in _LEVELS.items():
                active = lvl == self.param.level
                self._ring(p, y, x0, x1, accent if active else QColor("#C6CCE8"), 2.6 if active else 1.2)
            y, x0, x1 = _LEVELS[self.param.level]
            p.setPen(QPen(accent, 1.4))
            p.drawLine(QPointF(x0 - 6, y), QPointF(10, y))
            p.setPen(accent)
            p.drawText(QRectF(8, y - 24, 90, 20), Qt.AlignLeft | Qt.AlignVCenter, f"Уровень {self.param.level}")
        elif self.param.measure == "height":
            self._ring(p, _LEVELS[4][0] - 30, 108, 170, accent, 2.6)
            self._dimension(p, 238, _LEVELS[4][0] - 30, _FLOOR_Y, accent, "Высота ноги")
        elif self.param.measure == "shell":
            top = _LEVELS[4][0] + 6
            shell = QPainterPath()
            shell.addRect(QRectF(80, top, 110, _FLOOR_Y - 36 - top))
            p.save()
            p.setClipPath(leg)
            p.fillPath(shell, QColor(70, 86, 168, 70))
            p.restore()
            self._dimension(p, 238, top, _FLOOR_Y - 36, accent, "Остаток голени")

    @staticmethod
    def _ring(p: QPainter, y: float, x0: float, x1: float, color: QColor, width: float) -> None:
        rect = QRectF(x0 - 4, y - 7, (x1 - x0) + 8, 14)
        pen = QPen(color, width)
        p.setPen(pen)
        p.drawArc(rect, 180 * 16, 180 * 16)          # передняя половина — сплошная
        pen.setStyle(Qt.DashLine)
        p.setPen(pen)
        p.drawArc(rect, 0, 180 * 16)                  # задняя — пунктир

    @staticmethod
    def _dimension(p: QPainter, x: float, y0: float, y1: float, color: QColor, text: str) -> None:
        p.setPen(QPen(color, 2))
        p.drawLine(QPointF(x, y0), QPointF(x, y1))
        for y, d in ((y0, 1), (y1, -1)):
            p.drawLine(QPointF(x - 8, y), QPointF(x + 8, y))
            p.drawLine(QPointF(x, y), QPointF(x - 5, y + 8 * d))
            p.drawLine(QPointF(x, y), QPointF(x + 5, y + 8 * d))
        p.save()
        p.translate(x + 22, (y0 + y1) / 2)
        p.rotate(-90)
        p.drawText(QRectF(-80, -12, 160, 24), Qt.AlignCenter, text)
        p.restore()
