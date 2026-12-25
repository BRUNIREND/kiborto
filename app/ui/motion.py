# -*- coding: utf-8 -*-
"""Движение в интерфейсе: короткие переходы на смене состояний.

Правила: 120–250 мс для интерфейса и до 400 мс для камеры, ввод не блокируется, ничего не мигает.
Если переходы выключены, animate() сразу ставит конечное состояние. Кто решает, по старшинству:
переменная KIBORTO_NO_MOTION (1 — выключить, 0 — включить; для проверок), переключатель
«Плавные переходы» в настройках программы, настройка эффектов анимации в системе.
"""
from __future__ import annotations

import logging
import os
import sys
from functools import lru_cache
from typing import Callable, Optional

from PySide6.QtCore import QEasingCurve, QObject, QPoint, QRect, Qt, QVariantAnimation
from PySide6.QtGui import QPainter, QPixmap
from PySide6.QtWidgets import QApplication, QWidget

log = logging.getLogger("motion")

FAST = 120        # закрытие
BASE = 180        # появление, переключатели
SCREEN = 220      # смена экрана, раскрытие панели
CAMERA = 380      # подлёт камеры

OUT = QEasingCurve.OutCubic
IN_OUT = QEasingCurve.InOutCubic

_live: list = []
_mode = "system"


@lru_cache(maxsize=1)
def _mac_reduced() -> bool:
    import subprocess
    try:
        r = subprocess.run(["defaults", "read", "com.apple.universalaccess", "reduceMotion"],
                           capture_output=True, text=True, timeout=1)
        return r.stdout.strip() == "1"
    except Exception:
        return False


def set_mode(mode: str) -> None:
    """Выбор из настроек программы: system, on или off."""
    global _mode
    _mode = mode if mode in ("on", "off") else "system"


def enabled() -> bool:
    """Разрешено ли движение сейчас."""
    forced = os.environ.get("KIBORTO_NO_MOTION")
    if forced in ("0", "1"):
        return forced == "0"
    if _mode != "system":
        return _mode == "on"
    if sys.platform == "win32":
        try:
            import ctypes
            on = ctypes.c_int(1)
            if ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(on), 0):   # GETCLIENTAREAANIMATION
                return bool(on.value)
        except Exception:
            log.debug("Не удалось прочитать настройку анимации", exc_info=True)
        return True
    return not (sys.platform == "darwin" and _mac_reduced())


def _forget(owner: QObject, key: str, anim) -> None:
    bag = getattr(owner, "_motions", {})
    if bag.get(key) is anim:
        del bag[key]
    if anim in _live:
        _live.remove(anim)


def stop(owner: QObject, key: str) -> None:
    """Остановить движение там, где оно сейчас (done не вызывается)."""
    anim = getattr(owner, "_motions", {}).get(key)
    if anim is not None:
        _forget(owner, key, anim)
        anim.stop()
        anim.deleteLater()


def running(owner: QObject, key: str) -> bool:
    return key in getattr(owner, "_motions", {})


def animate(owner: QObject, key: str, step: Callable[[float], None], start: float = 0.0, end: float = 1.0,
            ms: int = BASE, curve=OUT, done: Optional[Callable[[], None]] = None) -> None:
    """Вызывать step(значение) от start до end. Новое движение с тем же ключом заменяет прежнее."""
    stop(owner, key)
    if not enabled() or start == end:
        step(end)
        if done:
            done()
        return
    step(start)
    anim = QVariantAnimation(owner)
    anim.setStartValue(float(start))
    anim.setEndValue(float(end))
    anim.setDuration(ms)
    anim.setEasingCurve(QEasingCurve(curve))
    if not hasattr(owner, "_motions"):
        owner._motions = {}
    owner._motions[key] = anim
    _live.append(anim)

    def finish():
        _forget(owner, key, anim)
        anim.deleteLater()
        step(float(end))
        if done:
            done()

    anim.valueChanged.connect(lambda v: step(float(v)))
    anim.finished.connect(finish)
    anim.start()


def settle() -> None:
    """Довести все переходы до конца сразу (нужно фототуру перед снимком)."""
    for anim in list(_live):
        try:
            anim.setCurrentTime(anim.duration())
        except RuntimeError:                      # владелец уже удалён вместе с анимацией
            if anim in _live:
                _live.remove(anim)


# ── снимки экрана для переходов ───────────────────────────────────────
class ScreenFade(QWidget):
    """Снимок прежнего экрана поверх нового; растворяется.

    Отдельное окно: 3D-область — нативное окно OpenGL, обычный виджет оказался бы под ней."""

    def __init__(self, area: QWidget, shot: QPixmap):
        super().__init__(area.window(), Qt.ToolTip | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint
                         | Qt.WindowTransparentForInput)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_OpaquePaintEvent)
        self._shot = shot
        self.setGeometry(QRect(area.mapToGlobal(QPoint(0, 0)), area.size()))

    def paintEvent(self, _):
        QPainter(self).drawPixmap(self.rect(), self._shot)

    @classmethod
    def cover(cls, area: QWidget, shot: Callable[[], QPixmap], by_user: bool = True) -> Optional["ScreenFade"]:
        """Закрыть область снимком. None — переход не нужен (движение выключено, окно скрыто, открыт диалог).

        by_user=False — смена пришла сама (модель посчиталась): если человек в другой программе,
        снимок поверх неё не показываем."""
        if not enabled() or not area.isVisible() or area.window().isMinimized():
            return None
        if QApplication.activeModalWidget() is not None:
            return None
        if not by_user and QApplication.applicationState() != Qt.ApplicationActive:
            return None
        fade = cls(area, shot())
        fade.show()
        fade.repaint()
        return fade

    def leave(self, ms: int = SCREEN) -> None:
        animate(self, "fade", self.setWindowOpacity, 1.0, 0.0, ms, IN_OUT, self.close)


class SwapFade(QWidget):
    """Переход между двумя снимками внутри виджета: сам фон (размытие) при этом не перерисовывается."""

    def __init__(self, host: QWidget, before: QPixmap, after: QPixmap):
        super().__init__(host)
        self.setAttribute(Qt.WA_OpaquePaintEvent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self._before, self._after, self._t = before, after, 0.0
        self.setGeometry(host.rect())
        self.show()
        self.raise_()

    def _step(self, t: float) -> None:
        self._t = t
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.drawPixmap(self.rect(), self._before)
        p.setOpacity(self._t)
        p.drawPixmap(self.rect(), self._after)

    def play(self, done: Callable[[], None], ms: int = BASE) -> None:
        animate(self, "swap", self._step, 0.0, 1.0, ms, OUT, done)

    def remove(self) -> None:
        self.hide()
        self.deleteLater()
