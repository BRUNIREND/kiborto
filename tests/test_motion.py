# -*- coding: utf-8 -*-
"""Движение: камера летит по дуге, а выключенная анимация сразу даёт конечное состояние."""
import os

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")

from PySide6.QtCore import QObject  # noqa: E402

from app.ui import motion  # noqa: E402
from app.ui.viewport import blend_view, from_orbit, orbit  # noqa: E402


def test_orbit_roundtrip():
    for v in ([0.55, -1.0, 0.32], [-2.0, 0.1, -0.4], [0.0, 0.0, 3.0]):
        assert np.allclose(from_orbit(*orbit(np.array(v))), v)


def test_blend_reaches_goal_and_keeps_distance():
    a = (np.zeros(3), 3.0, 0.2, 1.0, 30.0)
    b = (np.ones(3), -3.0, 0.4, 1.0, 12.0)
    end = blend_view(a, b, 1.0)
    assert np.allclose(end[0], b[0]) and np.allclose(from_orbit(*end[1:4]), from_orbit(*b[1:4]))
    assert end[4] == pytest.approx(12.0)
    mid = blend_view(a, b, 0.5)
    assert mid[3] == pytest.approx(1.0)                      # не проходит сквозь модель
    assert abs(mid[1]) > 3.0                                 # короткая дуга через ±180°, а не через 0


def test_setting_overrides_system(monkeypatch):
    monkeypatch.delenv("KIBORTO_NO_MOTION", raising=False)
    try:
        motion.set_mode("on")
        assert motion.enabled()
        motion.set_mode("off")
        assert not motion.enabled()
    finally:
        motion.set_mode("system")


def test_disabled_motion_jumps_to_end(monkeypatch):
    monkeypatch.setenv("KIBORTO_NO_MOTION", "1")
    seen = []
    motion.animate(QObject(), "x", seen.append, 0.0, 1.0, done=lambda: seen.append("done"))
    assert seen == [1.0, "done"]
