# -*- coding: utf-8 -*-
"""Стартовый экран: логотип и три действия (макет 01_start.png)."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QGraphicsBlurEffect, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from app.ui import icons
from app.ui.widgets import add_shadow, label


class StartCard(QFrame):
    clicked = Signal()

    def __init__(self, title: str, asset: str, svg: str, parent=None):
        super().__init__(parent)
        self.setObjectName("StartCard")
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(212, 212)
        add_shadow(self, blur=30, dy=6, alpha=22)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 22, 16, 18)
        lay.setSpacing(10)
        pic = QLabel()
        pic.setPixmap(icons.asset_or_svg(asset, svg, 112, 112))
        pic.setAlignment(Qt.AlignCenter)
        lay.addWidget(pic, 1)
        text = label(title, "StartCardTitle", wrap=True)
        text.setAlignment(Qt.AlignCenter)
        text.setMinimumHeight(44)
        lay.addWidget(text)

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

        self.inner = QWidget(self)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.addWidget(self.inner)

        lay = QVBoxLayout(self.inner)
        lay.setContentsMargins(40, 40, 40, 40)
        lay.addStretch(3)
        logo = QLabel()
        logo.setPixmap(icons.asset_or_svg("logo", icons.LOGO, 250, 84))
        logo.setAlignment(Qt.AlignCenter)
        lay.addWidget(logo)
        lay.addSpacing(18)
        sub = label("Моделирование косметической оболочки", "BrandSubtitle")
        sub.setAlignment(Qt.AlignCenter)
        lay.addWidget(sub)
        lay.addStretch(2)

        cards = QHBoxLayout()
        cards.setSpacing(30)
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
        """Размытие фона под модальным окном (как на макетах 02/03)."""
        if on:
            eff = QGraphicsBlurEffect(self.inner)
            eff.setBlurRadius(14)
            self.inner.setGraphicsEffect(eff)
        else:
            self.inner.setGraphicsEffect(None)
