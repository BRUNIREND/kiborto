# -*- coding: utf-8 -*-
"""Общие элементы интерфейса: карточки, поля, модальные окна, тосты, спиннер."""
from __future__ import annotations

from functools import lru_cache
from typing import Callable, List, Optional

from PySide6.QtCore import QEvent, QObject, QPoint, QRect, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap, QRegion
from PySide6.QtWidgets import (QAbstractButton, 
    QDialog, QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QToolButton, QVBoxLayout, QWidget,
)

from app.ui import icons, motion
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
    """Карточка. С тенью (shadow=True) сама прозрачная: фон, рамку и тень рисует под ней CardBack."""

    def __init__(self, parent=None, shadow: bool = True, name: str = "Card"):
        super().__init__(parent)
        self.look = name
        self.setObjectName(name + "Flat" if shadow else name)


@lru_cache(maxsize=12)
def _card_picture(name: str, width: int, height: int, ratio: float) -> QPixmap:
    """Готовая карточка с тенью. Эффект тени Qt считает размытие заново на каждой перерисовке
    (10–15 мс), поэтому считаем один раз на размер, а дальше рисуем картинку."""
    m = CardBack.MARGIN
    stage = QWidget()
    sample = QFrame(stage)
    sample.setObjectName(name)
    sample.setGeometry(m, m, width, height)
    add_shadow(sample)
    stage.resize(width + 2 * m, height + 2 * m)
    stage.ensurePolished()
    pic = QPixmap(round(stage.width() * ratio), round(stage.height() * ratio))
    pic.setDevicePixelRatio(ratio)
    pic.fill(Qt.transparent)
    stage.render(pic, QPoint(0, 0), QRegion(), QWidget.DrawChildren)
    return pic


class CardBack(QObject):
    """Подложка карточки: рисует её родитель в своём paintEvent (back.paint(p))."""
    MARGIN = 48                                  # размытие 36 + сдвиг тени 8 с запасом

    def __init__(self, host: QWidget, card: Card):
        super().__init__(host)
        self._host, self._card = host, card
        card.installEventFilter(self)

    def eventFilter(self, obj, ev):
        if ev.type() in (QEvent.Move, QEvent.Resize):
            self._host.update()                  # тень шире самой карточки
        return False

    def paint(self, p: QPainter) -> None:
        card, m = self._card, self.MARGIN
        if card.width() > 0 and card.height() > 0:
            pic = _card_picture(card.look, card.width(), card.height(), self._host.devicePixelRatioF())
            p.drawPixmap(card.mapTo(self._host, QPoint(-m, -m)), pic)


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
    RISE = 10

    def __init__(self, parent: QWidget, title: str, subtitle: str = "", width: int = 520,
                 closable: bool = True):
        super().__init__(parent.window(), Qt.Dialog | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setModal(True)
        self._host = parent.window()
        self._closable = closable
        self._leaving = False

        outer = QVBoxLayout(self)
        outer.setAlignment(Qt.AlignCenter)
        self.card = Card(self, shadow=True, name="DialogCard")
        self.card.setFixedWidth(width)
        outer.addWidget(self.card, 0, Qt.AlignCenter)
        self._back = CardBack(self, self.card)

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
        if not ev.spontaneous():                    # не при разворачивании свёрнутого окна
            self._leaving = False
            motion.animate(self, "fade", self._appear, 0.0, 1.0, motion.BASE)

    def _appear(self, t: float) -> None:
        """Подложка и карточка проявляются, карточка приподнимается на RISE пикселей."""
        self.setWindowOpacity(t)
        area = self.layout().contentsRect()
        x = area.x() + (area.width() - self.card.width()) // 2
        y = area.y() + (area.height() - self.card.height()) // 2
        self.card.move(x, y + round((1.0 - t) * self.RISE))

    def done(self, result: int) -> None:
        """Любое закрытие (accept, reject, крестик, Esc): сначала гаснем, потом закрываемся."""
        if self._leaving:
            return
        if not self.isVisible() or not motion.enabled():
            super().done(result)
            return
        self._leaving = True
        motion.animate(self, "fade", self.setWindowOpacity, self.windowOpacity(), 0.0, motion.FAST,
                       done=lambda: QDialog.done(self, result))

    def paintEvent(self, _):
        p = QPainter(self)
        p.fillRect(self.rect(), C.TINT)
        self._back.paint(p)

    def keyPressEvent(self, ev):
        if self._leaving or (ev.key() == Qt.Key_Escape and not self._closable):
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
        self._place = host.mapToGlobal(QPoint(host.width() // 2 - self.width() // 2, 40 - self.height() // 2 + 2))
        self.move(self._place)
        QTimer.singleShot(ms, self._leave)

    def showEvent(self, ev):
        super().showEvent(ev)
        motion.animate(self, "fade", self._step, 0.0, 1.0, motion.BASE)

    def _step(self, t: float) -> None:
        self.setWindowOpacity(t)
        self.move(self._place - QPoint(0, round((1.0 - t) * 8)))

    def _leave(self) -> None:
        motion.animate(self, "fade", self._step, 1.0, 0.0, motion.BASE, motion.IN_OUT, self.close)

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
        self._pos = 0.0                          # 0 — выключен, 1 — включён, между — кружок в пути
        self.toggled.connect(self._slide)

    def _slide(self, on: bool) -> None:
        end = 1.0 if on else 0.0
        if self.isVisible():
            motion.animate(self, "slide", self._set_pos, self._pos, end, 160, motion.IN_OUT)
        else:
            motion.stop(self, "slide")
            self._set_pos(end)

    def _set_pos(self, pos: float) -> None:
        self._pos = pos
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        t = self._pos
        if self.hasFocus():                          # кольцо фокуса с клавиатуры
            p.setPen(QPen(QColor(C.FOCUS), 2))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(self.rect().adjusted(1, 1, -1, -1), 12, 12)
        p.setPen(Qt.NoPen)
        a, b = QColor(C.FIELD_BORDER), QColor(C.ACCENT)
        p.setBrush(QColor(*(round(x + (y - x) * t) for x, y in zip(a.getRgb()[:3], b.getRgb()[:3]))))
        p.drawRoundedRect(self.rect().adjusted(2, 2, -2, -2), 11, 11)
        p.setBrush(QColor("white"))
        p.drawEllipse(QRectF(5 + (self.width() - 26) * t, 5, 16, 16))


class Reveal(QWidget):
    """Раздвижной блок: содержимое не сжимается, а открывается сверху вниз."""
    FREE = 16777215                              # QWIDGETSIZE_MAX — высота не ограничена

    def __init__(self, inner: QWidget, opened: bool = False, hold: Optional[QWidget] = None):
        """hold — сосед сверху: на время движения его высота закреплена, чтобы раскладка его не сжимала."""
        super().__init__()
        self.inner = inner
        self._hold = hold
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(inner)
        self.setVisible(opened)

    def _limit(self, w: QWidget, lo: int, hi: int) -> None:
        w.setMinimumHeight(lo)
        w.setMaximumHeight(hi)

    def _set_height(self, h: float) -> None:
        self._limit(self, round(h), round(h))

    def set_open(self, on: bool) -> None:
        now = self.height() if self.isVisible() else 0
        parent = self.parentWidget()
        if not motion.enabled() or parent is None or not parent.isVisible():
            motion.stop(self, "open")
            self._release()
            self.setVisible(on)
            return
        self._limit(self.inner, 0, self.FREE)
        self._set_height(now)
        self.show()
        if parent.layout() is not None:
            parent.layout().activate()           # узнать настоящую ширину: от неё зависит перенос строк
        lay = self.inner.layout()
        lay.activate()
        full = max(lay.totalSizeHint().height(), lay.totalMinimumSize().height())
        if lay.hasHeightForWidth():
            full = max(lay.totalHeightForWidth(self.width()), lay.totalMinimumSize().height())
        if self._hold is not None:
            self._hold.setMinimumHeight(self._hold.height())
        self._limit(self.inner, full, full)      # само содержимое на время движения не меняется
        motion.animate(self, "open", self._set_height, now, full if on else 0, motion.SCREEN, motion.IN_OUT,
                       self._opened if on else self._closed)

    def _release(self) -> None:
        self._limit(self.inner, 0, self.FREE)
        self._limit(self, 0, self.FREE)
        if self._hold is not None:
            self._hold.setMinimumHeight(0)

    def _opened(self) -> None:
        self._release()

    def _closed(self) -> None:
        self.hide()
        self._release()


def fade_in(widget: QWidget, ms: int = 180) -> None:
    """Мягкое появление при смене состояния (v2: движение только на смене состояний, 150–200 мс)."""
    from PySide6.QtCore import QPropertyAnimation
    from PySide6.QtWidgets import QGraphicsOpacityEffect
    if not motion.enabled():
        return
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
