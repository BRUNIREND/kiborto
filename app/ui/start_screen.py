# -*- coding: utf-8 -*-
"""Стартовый экран: логотип и три действия (макет 01_start.png)."""
from __future__ import annotations

from PySide6.QtCore import QPointF, Qt, Signal
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPolygonF
from PySide6.QtWidgets import QFrame, QGraphicsBlurEffect, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from app.ui import icons, motion
from app.ui.widgets import add_shadow, label


class StartCard(QFrame):
    clicked = Signal()

    def __init__(self, title: str, asset: str, svg: str, parent=None):
        super().__init__(parent)
        self.setObjectName("StartCard")
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)          # v2: доступно с клавиатуры (Tab, Enter/пробел)
        self.setAccessibleName(title)
        self.setFixedSize(248, 248)
        add_shadow(self, blur=40, dy=10, alpha=26)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 24, 18, 20)
        lay.setSpacing(8)
        pic = QLabel()
        pic.setPixmap(icons.asset_or_svg(asset, svg, 136, 136))
        pic.setAlignment(Qt.AlignCenter)
        lay.addWidget(pic, 1)
        text = label(title, "StartCardTitle", wrap=True)
        text.setAlignment(Qt.AlignCenter)
        text.setMinimumHeight(44)
        lay.addWidget(text)

    def keyPressEvent(self, ev):
        if ev.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            self.clicked.emit()
            return
        super().keyPressEvent(ev)

    def mouseReleaseEvent(self, ev):
        if ev.button() == Qt.LeftButton and self.rect().contains(ev.position().toPoint()):
            self.clicked.emit()
        super().mouseReleaseEvent(ev)


class StartScreen(QWidget):
    newProject = Signal()
    openProject = Signal()
    openGuide = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("StartScreen")
        self.setAttribute(Qt.WA_StyledBackground, True)

        self._swap = None
        self.inner = QWidget(self)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.addWidget(self.inner)

        lay = QVBoxLayout(self.inner)
        lay.setContentsMargins(40, 40, 40, 40)
        lay.addStretch(3)
        logo = QLabel()
        logo.setPixmap(icons.asset_or_svg("logo", icons.LOGO, 300, 101))
        logo.setAlignment(Qt.AlignCenter)
        lay.addWidget(logo)
        lay.addSpacing(22)
        sub = label("Моделирование косметической оболочки", "BrandSubtitle")
        sub.setAlignment(Qt.AlignCenter)
        lay.addWidget(sub)
        lay.addStretch(2)

        cards = QHBoxLayout()
        cards.setSpacing(36)
        cards.addStretch(1)
        for title, asset, svg, sig in (
            ("Новый проект", "start_new", icons.START_NEW, self.newProject),
            ("Открыть проект", "start_open", icons.START_OPEN, self.openProject),
            ("Обучение и\nподсказки", "start_guide", icons.START_GUIDE, self.openGuide),
        ):
            card = StartCard(title, asset, svg)
            card.clicked.connect(sig)
            cards.addWidget(card)
        cards.addStretch(1)
        lay.addLayout(cards)
        lay.addStretch(4)

    def set_blurred(self, on: bool) -> None:
        """Размытие фона под модальным окном (как на макетах 02/03), с мягким переходом."""
        soft = motion.enabled() and self.isVisible()
        before = self.grab() if soft else None
        if self._swap is not None:                  # прежний переход не закончился — он уже на снимке
            motion.stop(self._swap, "swap")
            self._swap.remove()
            self._swap = None
        if on:
            eff = QGraphicsBlurEffect(self.inner)
            eff.setBlurRadius(9)
            self.inner.setGraphicsEffect(eff)
        else:
            self.inner.setGraphicsEffect(None)
        if soft:
            self._swap = motion.SwapFade(self, before, self.grab())
            self._swap.play(self._swap_done)

    def _swap_done(self) -> None:
        self._swap.remove()
        self._swap = None

    def paintEvent(self, ev):
        """Световые полосы по диагонали, как блики на стекле в макете."""
        super().paintEvent(ev)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        for x0, width, alpha in ((0.08, 0.10, 70), (0.30, 0.05, 45), (0.70, 0.16, 55), (0.92, 0.06, 40)):
            a, b = w * x0, w * (x0 + width)
            poly = QPolygonF([QPointF(a, 0), QPointF(b, 0), QPointF(b - h * 0.55, h), QPointF(a - h * 0.55, h)])
            g = QLinearGradient(0, 0, 0, h)
            g.setColorAt(0, QColor(255, 255, 255, alpha))
            g.setColorAt(1, QColor(255, 255, 255, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(g)
            p.drawPolygon(poly)
