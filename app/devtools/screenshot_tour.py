# -*- coding: utf-8 -*-
"""Фототур: приложение само проходит по экранам и сохраняет скриншоты.

    python main.py --screenshot-tour docs/screens

Нужен для сверки с макетами (дизайнер, разработчик) без ручного прокликивания.
Работает на временной базе с вымышленными пациентами, реальные данные не трогает.
"""
from __future__ import annotations

import logging
import os
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

from PySide6.QtCore import QObject, QPoint, QRect, QTimer
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QApplication, QLabel

log = logging.getLogger("tour")

DEMO_PATIENTS = [
    ("Иванов Иван Иванович", 3), ("Петров Алексей Сергеевич", 5), ("Смирнова Анна Викторовна", 7),
    ("Кузнецов Дмитрий Андреевич", 9), ("Соколова Елена Игоревна", 12), ("Морозов Павел Олегович", 15),
    ("Волкова Мария Алексеевна", 19), ("Новиков Сергей Петрович", 22),
]


def prepare_data_dir() -> Path:
    """Временная папка данных — вызывать до создания главного окна."""
    path = Path(tempfile.mkdtemp(prefix="kiborto_tour_"))
    os.environ["KIBORTO_DATA_DIR"] = str(path)
    return path


class Tour(QObject):
    def __init__(self, window, out_dir: Path):
        super().__init__()
        self.w = window
        self.out = Path(out_dir)
        self.out.mkdir(parents=True, exist_ok=True)
        self._wait_left = 0
        self.steps = [self.seed, self.start, self.new_dialog, self.open_dialog, self.guide,
                      self.settings_dialog, self.editor_loading, self.editor,
                      self.wait_model, self.editor_shot, self.live_edit,
                      self.wait_model, self.editor_live, self.hint, self.all_hints, self.errors,
                      self.advanced, self.assembly, self.show_mount, self.fit_fail, self.wait_model, self.fit_shot, self.fit_place, self.fit_restore,
                      self.wait_model, self.export_confirm,
                      self.unsaved, self.toast, self.export_run, self.wait_export, self.finish]

    def run(self):
        QTimer.singleShot(1200, self.next)

    def next(self, delay: int = 600):
        if not self.steps:
            return
        step = self.steps.pop(0)
        log.info("Шаг тура: %s", step.__name__)
        try:
            step()
        except Exception:
            log.exception("Ошибка шага %s", step.__name__)
            QTimer.singleShot(delay, self.next)

    def later(self, ms: int = 700):
        QTimer.singleShot(ms, self.next)

    # ── снимок окна с 3D и модальным окном поверх ─────────────────────
    @staticmethod
    def hide_user_paths(root) -> None:
        """Скриншоты лежат в публичном репозитории: имя пользователя компьютера в путях прячем."""
        home = str(Path.home())
        for lb in root.findChildren(QLabel):
            if home in lb.text():
                lb.setText(lb.text().replace(home, "C:\\Users\\doctor"))

    def shot(self, name: str, overlay=None):
        self.hide_user_paths(self.w)
        if overlay is not None:
            self.hide_user_paths(overlay)
        QApplication.processEvents()
        pm = self.w.grab()
        p = QPainter(pm)
        vp = self.w.editor.viewport
        if (self.w.stack.currentWidget() is self.w.editor and vp.plotter is not None
                and vp.stack.currentWidget() is vp.plotter.interactor):
            try:
                img = vp.plotter.screenshot(return_img=True)
                h, wdt = img.shape[:2]
                qimg = QImage(img.tobytes(), wdt, h, 3 * wdt, QImage.Format_RGB888)
                widget = vp.plotter.interactor
                p.drawImage(QRect(widget.mapTo(self.w, QPoint(0, 0)), widget.size()), qimg)
            except Exception:
                log.exception("Не удалось снять 3D-вид")
        if overlay is not None:
            off = overlay.mapToGlobal(QPoint(0, 0)) - self.w.mapToGlobal(QPoint(0, 0))
            p.drawPixmap(off, overlay.grab())
        p.end()
        path = self.out / f"{name}.png"
        pm.save(str(path))
        log.info("Сохранён %s", path)

    # ── шаги ──────────────────────────────────────────────────────────
    def seed(self):
        from app.core.session import ProjectSession
        repo = self.w.repo
        now = datetime.now()
        for name, days in reversed(DEMO_PATIENTS):
            s = ProjectSession.new(self.w.catalog, name, "Протез голени")
            pid = repo.create(name, s.notes, s.snapshot())
            ts = (now - timedelta(days=days)).isoformat(timespec="seconds")
            repo._conn.execute("UPDATE projects SET created_at = ?, updated_at = ? WHERE id = ?", (ts, ts, pid))
        repo._conn.commit()
        self.later(300)

    def start(self):
        self.shot("01_start")
        self.later()

    def new_dialog(self):
        from app.ui.dialogs import NewProjectDialog
        self.w.start.set_blurred(True)
        dlg = NewProjectDialog(self.w)
        dlg.name.setText("Иванов Иван Иванович")
        dlg.notes.setPlainText("Протез голени, левая сторона")
        dlg.show()
        QTimer.singleShot(500, lambda: (self.shot("02_new_project", dlg), dlg.done(0),
                                        self.w.start.set_blurred(False), self.later(400)))

    def open_dialog(self):
        from app.ui.dialogs import OpenProjectDialog
        self.w.start.set_blurred(True)
        dlg = OpenProjectDialog(self.w, self.w.repo)
        dlg.show()
        QTimer.singleShot(500, lambda: (self.shot("03_open_project", dlg), dlg.done(0),
                                        self.w.start.set_blurred(False), self.later(400)))

    def guide(self):
        from app.ui.dialogs import GuideDialog
        self.w.start.set_blurred(True)
        dlg = GuideDialog(self.w, self.w.catalog)
        dlg.show()
        QTimer.singleShot(500, lambda: (self.shot("10_guide", dlg), dlg.done(0),
                                        self.w.start.set_blurred(False), self.later(400)))

    def settings_dialog(self):
        from app.ui.dialogs import SettingsDialog
        dlg = SettingsDialog(self.w, self.w.settings, self.w.engine_status())
        dlg.show()
        QTimer.singleShot(500, lambda: (self.shot("11_settings", dlg), dlg.done(0), self.later(400)))

    def editor_loading(self):
        """Состояние «модель ещё готовится» — как видит его пользователь при первом открытии."""
        from app.core.session import ProjectSession
        s = ProjectSession.new(self.w.catalog, "Петров Алексей Сергеевич")
        self.w.editor.session = s
        self.w.editor.panel.load(s)
        self.w.stack.setCurrentWidget(self.w.editor)
        vp = self.w.editor.viewport
        vp.show_message("Подготовка модели…", "Модуль расчёта формы запускается. Это занимает несколько секунд.",
                        busy=True)
        QTimer.singleShot(400, lambda: (self.shot("12_editor_loading"), self.later(200)))

    def toast(self):
        from app.ui.widgets import Toast
        t = Toast(self.w.editor.panel, "Проект сохранён")
        t.show()
        QTimer.singleShot(300, lambda: (self.shot("13_toast", t), t.close(), self.later(300)))

    def editor(self):
        from app.core.session import ProjectSession
        rec = next(r for r in self.w.repo.list() if r.patient_name.startswith("Иванов"))
        s = ProjectSession.restore(self.w.catalog, rec.id, rec.patient_name, rec.notes, rec.created_at,
                                   self.w.repo.values(rec.id))
        self.w._open_editor(s)
        for pid, text in (("girth_1", "250"), ("girth_2", "350"), ("girth_3", "470"), ("girth_4", "360")):
            self.w.editor.panel.rows[pid].field.set_text(text)
            self.w.editor._on_edit(pid, text)
            self.w.editor._on_commit(pid)          # как Enter после ввода
        self._wait_left = 120            # до 60 с на первый расчёт Blender
        self.later(500)

    def wait_model(self):
        vp = self.w.editor.viewport
        ed = self.w.editor
        settled = vp.has_model() and not vp.is_busy() and not ed._refine.isActive()
        if settled or self._wait_left <= 0:
            if self._wait_left <= 0:
                log.warning("Модель не дождались — снимок как есть")
            self.later(800)
            return
        self._wait_left -= 1
        self.steps.insert(0, self.wait_model)
        self.later(500)

    def editor_shot(self):
        self.shot("04_editor")
        self.later()

    def live_edit(self):
        """Правка значения на лету: проверяем, что модель пересчитывается."""
        ed = self.w.editor
        ed.panel.rows["girth_3"].field.set_text("540")
        ed._on_edit("girth_3", "540")
        self._wait_left = 60
        self.later(300)

    def editor_live(self):
        self.shot("04b_editor_after_edit")
        self.later()

    def hint(self):
        from app.ui.dialogs import HintDialog
        dlg = HintDialog(self.w.editor, self.w.catalog.get("girth_1"))
        self.w.editor.panel.set_help_active("girth_1", True)
        dlg.show()
        QTimer.singleShot(500, lambda: (self.shot("05_hint", dlg), dlg.done(0),
                                        self.w.editor.panel.set_help_active("girth_1", False), self.later(400)))

    def all_hints(self):
        """Окна подсказок всех параметров: docs/screens/hints/<id>.png."""
        from app.ui.dialogs import HintDialog
        (self.out / "hints").mkdir(exist_ok=True)
        ed = self.w.editor
        height = ed.session.states["leg_height"]
        was = height.confirmed
        shots = [("girth_2_no_height", "girth_2", False)] + [(p.id, p.id, True) for p in self.w.catalog.params]
        for name, pid, height.confirmed in shots:
            dlg = HintDialog(ed, self.w.catalog.get(pid), ed.session.hint_mark(pid))
            dlg.show()
            QApplication.processEvents()
            dlg.card.grab().save(str(self.out / "hints" / f"{name}.png"))
            dlg.done(0)
        height.confirmed = was
        self.later(300)

    def errors(self):
        ed = self.w.editor
        for pid, text in (("girth_2", ""), ("mount_height", "600")):
            ed.panel.rows[pid].field.set_text(text)
            ed._on_edit(pid, text)
        self.shot("06_field_errors")
        for pid, text in (("girth_2", "350"), ("mount_height", "65")):
            ed.panel.rows[pid].field.set_text(text)
            ed._on_edit(pid, text)
        self.later()

    def advanced(self):
        self.w.editor.panel.adv_toggle.setChecked(True)
        QTimer.singleShot(400, lambda: (self.shot("14_advanced"), self.later(200)))

    def assembly(self):
        """Инструкция по сборке: окно целиком и вся страница с шагами."""
        from app.core import assembly
        from app.ui.dialogs import AssemblyDialog
        dlg = AssemblyDialog(self.w.editor, assembly.load())
        dlg.show()
        QTimer.singleShot(500, lambda: (self.shot("18_assembly", dlg),
                                        dlg.area.widget().grab().save(str(self.out / "18_assembly_page.png")),
                                        dlg.done(0), self.later(400)))

    def show_mount(self):
        """Переключатель «Показать крепление»: видно деталь внутри прозрачной оболочки."""
        vp = self.w.editor.viewport
        vp.mount_toggle.setChecked(True)
        QTimer.singleShot(400, lambda: (self.shot("19_show_mount"), vp.mount_toggle.setChecked(False), self.later(300)))

    def fit_fail(self):
        """Худая щиколотка — крепление не помещается, панель показывает проблему."""
        ed = self.w.editor
        for pid, text in (("girth_1", "160"), ("girth_2", "230"), ("girth_3", "470")):
            ed.panel.rows[pid].field.set_text(text)
            ed._on_edit(pid, text)
        self._wait_left = 60
        self.later(400)

    def fit_shot(self):
        log.info("Проверка крепления: %s", self.w.editor._last_fit)
        self.shot("15_fit_warning")
        self.later()

    def fit_place(self):
        """«Показать место»: камера на проблемное сечение, полоса подсвечена."""
        self.w.editor.panel.fit.action.click()
        QTimer.singleShot(500, lambda: (self.shot("16_fit_place"), self.later(200)))

    def fit_restore(self):
        ed = self.w.editor
        for pid, text in (("girth_1", "250"), ("girth_2", "350")):
            ed.panel.rows[pid].field.set_text(text)
            ed._on_edit(pid, text)
        ed.panel.adv_toggle.setChecked(False)
        self._wait_left = 60
        self.later(400)

    def export_confirm(self):
        from app.ui.widgets import MessageDialog
        ed = self.w.editor
        names = "\n".join("• " + self.w.catalog.get(pid).label for pid in ed.session.unconfirmed())
        dlg = MessageDialog(ed, "Есть неподтверждённые значения",
                            f"Эти параметры остались со значениями по умолчанию:\n{names}\n\n"
                            "Проверьте их перед печатью.",
                            [("Вернуться к параметрам", "Secondary"), ("Всё равно выгрузить", "Primary")], width=520)
        dlg.show()
        QTimer.singleShot(500, lambda: (self.shot("07_export_check", dlg), dlg.done(0), self.later(400)))

    def unsaved(self):
        from app.ui.widgets import MessageDialog
        dlg = MessageDialog(self.w, "Есть несохранённые изменения", "Сохранить изменения в проекте перед выходом?",
                            [("Отмена", "Secondary"), ("Выйти без сохранения", "Danger"),
                             ("Сохранить и выйти", "Primary")], width=560)
        dlg.show()
        QTimer.singleShot(500, lambda: (self.shot("08_unsaved", dlg), dlg.done(0), self.later(400)))

    def export_run(self):
        """Выгрузка целиком: выбор принтера → финальный расчёт → 3MF → «сохранение» в docs/screens."""
        import app.ui.export_dialog as ed_mod
        from app.ui.export_dialog import ExportDialog
        target = str(self.out / "export_test.3mf")
        ed_mod.QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (target, ""))
        ed = self.w.editor
        dlg = ExportDialog(ed, ed.session.patient_name, self.w.catalog.engine, self.w.settings,
                           lambda: self.w.engine.request_export(ed.session.engine_inputs()))
        ed._export = dlg
        dlg.show()
        self._export_dlg = dlg
        self._wait_left = 120
        QTimer.singleShot(500, lambda: (self.shot("17_export_options", dlg), dlg.start(), self.later(500)))

    def wait_export(self):
        dlg = self._export_dlg
        if dlg.go_btn.isVisible() and dlg._file is not None and not dlg._finished:
            self.shot("20_export_warning", dlg)          # не помещается в принтер — сохраняем всё равно
            dlg._save_anyway()
        if not dlg._finished and self._wait_left > 0:
            self._wait_left -= 1
            self.steps.insert(0, self.wait_export)
            self.later(500)
            return
        self.shot("09_export_done", dlg)
        log.info("Выгрузка: %s", dlg.message.text())
        dlg.force_close()
        self.w.editor._export = None
        self.later(400)

    def final_quality(self):
        """Замер полного качества (как при выгрузке) — время пишется в журнал."""
        eng = self.w.engine
        if eng is not None and self.w.editor.session:
            eng.request_export(self.w.editor.session.engine_inputs())
        self._wait_left = 120
        self.later(500)

    def wait_idle(self):
        eng = self.w.engine
        if eng is not None and eng.busy and self._wait_left > 0:
            self._wait_left -= 1
            self.steps.insert(0, self.wait_idle)
        self.later(500)

    def finish(self):
        if self.w.editor.session:
            self.w.editor.session.dirty = False
        log.info("Фототур завершён: %s", self.out)
        self.w.close()
        QApplication.quit()
