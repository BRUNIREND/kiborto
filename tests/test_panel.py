# -*- coding: utf-8 -*-
"""«Расширенный» раздвигается, а поля над ним стоят на месте."""
import os
import time

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")

from PySide6.QtCore import QEvent, QObject  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from app.core.params import ParamCatalog  # noqa: E402
from app.core.session import ProjectSession  # noqa: E402
from app.ui.params_panel import ParamsPanel  # noqa: E402


class Watch(QObject):
    def __init__(self, field):
        super().__init__(field)
        self.field, self.seen = field, set()
        field.installEventFilter(self)

    def eventFilter(self, obj, ev):
        if ev.type() == QEvent.Move:
            self.seen.add(obj.y())
        return False


def test_fields_stay_while_advanced_opens(monkeypatch):
    monkeypatch.setenv("KIBORTO_NO_MOTION", "0")
    app = QApplication.instance() or QApplication([])
    catalog = ParamCatalog.load()
    panel = ParamsPanel(catalog)
    panel.load(ProjectSession.new(catalog, "Иванов Иван Иванович"))
    panel.resize(520, 700)
    panel.show()

    def spin(seconds):
        end = time.perf_counter() + seconds
        while time.perf_counter() < end:
            app.processEvents()
            time.sleep(0.002)

    spin(0.2)
    last = panel.rows[catalog.basic()[-1].id].field
    before, watch = last.y(), Watch(last)
    for opened in (True, False, True):
        panel.adv_toggle.click()
        spin(0.5)
        assert panel.adv_box.isVisible() == opened
        assert last.y() == before
    assert watch.seen <= {before}
    assert panel.adv_box.height() > 100
    panel.close()
