# -*- coding: utf-8 -*-
"""Общие элементы интерфейса: карточки, поля, модальные окна, тосты, спиннер."""
from __future__ import annotations

from typing import Callable, List, Optional

from PySide6.QtCore import QEvent, QPoint, QRect, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (QAbstractButton, 
    QDialog, QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QToolButton, QVBoxLayout, QWidget,
)

from app.ui import icons
from app.ui.theme import C


def label(text: str, name: str = "", wrap: bool = False) -> QLabel:
    lbl = QLabel(text)
    if name:
        lbl.setObjectName(name)
    lbl.setWordWrap(wrap)
    return lbl


def separator(vertical: bool = False) -> QFrame:
    line = QFrame()
    line.setObjectName("VSeparator" if vertical else "Separator")
    return line


def button(text: str, kind: str = "Primary", on_click: Optional[Callable] = None) -> QPushButton:
    btn = QPushButton(text)
    btn.setObjectName(kind)
    btn.setCursor(Qt.PointingHandCursor)
    if on_click:
        btn.clicked.connect(on_click)
    return btn


def icon_button(body: str, tooltip: str, size: int = 20, name: str = "IconButton",
                on_click: Optional[Callable] = None) -> QToolButton:
    btn = QToolButton()
    btn.setObjectName(name)
    btn.setIcon(icons.icon(body, size))
    btn.setIconSize(QSize(size, size))
    btn.setToolTip(tooltip)
    btn.setCursor(Qt.PointingHandCursor)
    if on_click:
        btn.clicked.connect(on_click)
    return btn


def set_prop(widget: QWidget, name: str, value) -> None:
    """Динамическое свойство для QSS + перерисовка стиля."""
    if widget.property(name) == value:
        return
    widget.setProperty(name, value)
    widget.style().unpolish(widget)
    widget.style().polish(widget)
    widget.update()


def add_shadow(widget: QWidget, blur: int = 36, dy: int = 8, alpha: int = 28) -> None:
    """Мягкая тень. Не применять к виджетам, внутри которых есть 3D-вьюпорт."""
    eff = QGraphicsDropShadowEffect(widget)
    eff.setBlurRadius(blur)
    eff.setOffset(0, dy)
    eff.setColor(QColor(50, 60, 140, alpha))
    widget.setGraphicsEffect(eff)


class Card(QFrame):
    def __init__(self, parent=None, shadow: bool = True, name: str = "Card"):
        super().__init__(parent)
        self.setObjectName(name)
        if shadow:
            add_shadow(self)


class NumberField(QFrame):
    """Поле ввода числа с единицей измерения внутри рамки, как на макете."""
    textEdited = Signal(str)
    committed = Signal()

    def __init__(self, unit: str = "мм", parent=None):
        super().__init__(parent)
        self.setObjectName("NumberField")
        self.edit = QLineEdit()
        self.edit.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.edit.setMaxLength(8)
        self.unit = label(unit, "NumberUnit")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addWidget(self.edit, 1)
        lay.addWidget(self.unit)
        self.setFixedSize(128, 42)
        self.edit.textEdited.connect(self.textEdited)
        self.edit.editingFinished.connect(self.committed)
        self.edit.installEventFilter(self)

    def eventFilter(self, obj, ev):
        if obj is self.edit and ev.type() in (QEvent.FocusIn, QEvent.FocusOut):
            set_prop(self, "focus", ev.type() == QEvent.FocusIn)
        return False

    def set_text(self, text: str) -> None:
        if self.edit.text() != text:
            self.edit.setText(text)

    def set_state(self, default: bool, error: bool) -> None:
        set_prop(self.edit, "default", bool(default))
        set_prop(self, "error", bool(error))


class Spinner(QWidget):
    """Маленький вращающийся индикатор загрузки."""

    def __init__(self, size: int = 14, color: str = C.ACCENT, parent=None):
        super().__init__(parent)
        self._angle = 0
        self._color = QColor(color)
        self.setFixedSize(size, size)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(16)

    def _tick(self):
        self._angle = (self._angle + 8) % 360
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        pen = QPen(self._color, 2)
        pen.setCapStyle(Qt.RoundCap)
        p.setPen(pen)
        r = self.rect().adjusted(2, 2, -2, -2)
        p.drawArc(r, -self._angle * 16, 270 * 16)


# ── модальные окна ───────────────────────────────────────────────────
class OverlayDialog(QDialog):
    """Модальное окно поверх главного: затемнённая подложка во всё окно
    и карточка по центру (как на макетах).

    Сделано отдельным прозрачным окном верхнего уровня, а не дочерним виджетом:
    иначе 3D-вьюпорт (нативное OpenGL-окно) рисуется поверх подложки.
    """

    def __init__(self, parent: QWidget, title: str, subtitle: str = "", width: int = 520,
                 closable: bool = True):
        super().__init__(parent.window(), Qt.Dialog | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setModal(True)
        self._host = parent.window()
        self._closable = closable

        outer = QVBoxLayout(self)
        outer.setAlignment(Qt.AlignCenter)
        self.card = Card(self, shadow=True, name="DialogCard")
        self.card.setFixedWidth(width)
        outer.addWidget(self.card, 0, Qt.AlignCenter)

        self.body = QVBoxLayout(self.card)
        self.body.setContentsMargins(26, 22, 26, 20)
        self.body.setSpacing(12)

        head = QHBoxLayout()
        titles = QVBoxLayout()
        titles.setSpacing(2)
        self.title_label = label(title, "DialogTitle", wrap=True)
        titles.addWidget(self.title_label)
        if subtitle:
            self.subtitle_label = label(subtitle, "DialogSubtitle", wrap=True)
            titles.addWidget(self.subtitle_label)
        head.addLayout(titles, 1)
        if closable:
            close = icon_button(icons.CLOSE, "Закрыть", 22, on_click=self.reject)
            head.addWidget(close, 0, Qt.AlignTop)
        self.body.addLayout(head)
        self.body.addWidget(separator())

        self.content = QVBoxLayout()
        self.content.setSpacing(10)
        self.body.addLayout(self.content)

        self.footer_sep = separator()
        self.body.addWidget(self.footer_sep)
        self.footer = QHBoxLayout()
        self.footer.setSpacing(10)
        self.body.addLayout(self.footer)

    def showEvent(self, ev):
        host = self._host
        top_left = host.mapToGlobal(QPoint(0, 0))
        self.setGeometry(QRect(top_left, host.size()))
        super().showEvent(ev)

    def paintEvent(self, _):
        p = QPainter(self)
        p.fillRect(self.rect(), C.TINT)

    def keyPressEvent(self, ev):
        if ev.key() == Qt.Key_Escape and not self._closable:
            ev.ignore()
            return
        super().keyPressEvent(ev)

    def reject(self):
        if self._closable:
            super().reject()

    def force_close(self):
        self._closable = True
        super().reject()


class MessageDialog(OverlayDialog):
    """Сообщение или вопрос с набором кнопок. exec() возвращает индекс кнопки (или -1)."""

    def __init__(self, parent, title: str, text: str, buttons: List[tuple], width: int = 480,
                 details: str = ""):
        super().__init__(parent, title, width=width)
        msg = label(text, "HintText", wrap=True)
        msg.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.content.addWidget(msg)
        if details:
            det = label(details, "MutedSmall", wrap=True)
            det.setTextInteractionFlags(Qt.TextSelectableByMouse)
            self.content.addWidget(det)
        self.choice = -1
        self.footer.addStretch(1)
        for i, (text_, kind) in enumerate(buttons):
            btn = button(text_, kind)
            btn.clicked.connect(lambda _=False, i=i: self._pick(i))
            if i == 0:                      # v2: Enter — первый, безопасный вариант («Вернуться», «Понятно»)
                btn.setDefault(True)
                QTimer.singleShot(0, btn.setFocus)
            self.footer.addWidget(btn)

    def _pick(self, i: int):
        self.choice = i
        self.accept()

    @classmethod
    def ask(cls, parent, title, text, buttons, **kw) -> int:
        dlg = cls(parent, title, text, buttons, **kw)
        dlg.exec()
        return dlg.choice

    @classmethod
    def info(cls, parent, title, text, **kw) -> None:
        cls.ask(parent, title, text, [("Понятно", "Primary")], **kw)


class Toast(QFrame):
    """Короткое уведомление («Проект сохранён»): плашка с галочкой по центру верхней панели, исчезает сама."""

    def __init__(self, parent: QWidget, text: str, ms: int = 2400):
        host = parent.window()
        super().__init__(host, Qt.ToolTip | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_DeleteOnClose)
        pill = QFrame()
        pill.setObjectName("Toast")
        row = QHBoxLayout(pill)
        row.setContentsMargins(16, 10, 20, 10)
        row.setSpacing(10)
        mark = QLabel()
        mark.setPixmap(icons.render(icons._stroke(icons.CHECK, 18, "#FFFFFF", 2.4), 18, 18))
        row.addWidget(mark)
        row.addWidget(label(text, "ToastText"))
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(pill)
        self.adjustSize()
        self.move(host.mapToGlobal(QPoint(host.width() // 2 - self.width() // 2, 40 - self.height() // 2 + 2)))
        QTimer.singleShot(ms, self.close)

    @classmethod
    def show_text(cls, parent: QWidget, text: str) -> None:
        cls(parent, text).show()


class Toggle(QAbstractButton):
    """Переключатель-«таблетка», как «Расширенный» в слайсерах."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setFixedSize(44, 26)               # v2: место под кольцо фокуса

    def paintEvent(self, _):
        from PySide6.QtGui import QColor, QPainter
        from app.ui.theme import C
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        on = self.isChecked()
        if self.hasFocus():                          # кольцо фокуса с клавиатуры
            from PySide6.QtGui import QPen
            p.setPen(QPen(QColor(C.FOCUS), 2))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(self.rect().adjusted(1, 1, -1, -1), 12, 12)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(C.ACCENT if on else C.FIELD_BORDER))
        p.drawRoundedRect(self.rect().adjusted(2, 2, -2, -2), 11, 11)
        p.setBrush(QColor("white"))
        x = self.width() - 21 if on else 5
        p.drawEllipse(x, 5, 16, 16)


def fade_in(widget: QWidget, ms: int = 180) -> None:
    """Мягкое появление при смене состояния (v2: движение только на смене состояний, 150–200 мс)."""
    from PySide6.QtCore import QPropertyAnimation
    from PySide6.QtWidgets import QGraphicsOpacityEffect
    eff = QGraphicsOpacityEffect(widget)
    widget.setGraphicsEffect(eff)
    anim = QPropertyAnimation(eff, b"opacity", widget)
    anim.setDuration(ms)
    anim.setStartValue(0.0)
    anim.setEndValue(1.0)
    anim.finished.connect(lambda: widget.setGraphicsEffect(None))   # эффект не нужен после анимации
    anim.start(QPropertyAnimation.DeleteWhenStopped)


class FitBanner(QFrame):
    """Плашка «Крепление не помещается»: иконка, заголовок, текст и «Показать место»."""
    showRequested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("FitWarning")
        self.setAttribute(Qt.WA_StyledBackground, True)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(10)
        ic = QLabel()
        ic.setPixmap(icons.render(icons._stroke(icons.WARN, 20, C.WARNING, 2.0), 20, 20))
        ic.setAlignment(Qt.AlignTop)
        lay.addWidget(ic, 0, Qt.AlignTop)
        col = QVBoxLayout()
        col.setSpacing(6)
        self.title = label("", "FitWarningTitle", wrap=True)
        self.text = label("", "FitWarningText", wrap=True)
        self.action = button("Показать место", "WarnAction", self.showRequested.emit)
        self.action.setIcon(icons.icon(icons.TARGET, 14, C.WARNING, 2.0))
        self.action.setToolTip("Навести камеру на сечение, где крепление упирается в стенку")
        col.addWidget(self.title)
        col.addWidget(self.text)
        col.addWidget(self.action, 0, Qt.AlignLeft)
        lay.addLayout(col, 1)
        self.hide()

    def set_fit(self, title: str, text: str) -> None:
        was = self.isVisible()
        self.title.setText(title)
        self.text.setText(text)
        self.setVisible(bool(title))
        if title and not was:
            fade_in(self)


class Pill(QFrame):
    """Плашка-«таблетка» (индикатор расчёта, легенда): скругление рисуем сами — QSS у QFrame внутри
    карточки с VTK его не всегда применяет."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TranslucentBackground, True)

    def paintEvent(self, ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(C.LINE), 1))
        p.setBrush(QColor(250, 251, 255, 235))
        r = self.rect().adjusted(0, 0, -1, -1)
        p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        super().paintEvent(ev)
