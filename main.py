# -*- coding: utf-8 -*-
"""Точка входа Kiborto — моделирование косметической оболочки.

  python main.py                      — приложение
  python main.py --geometry-worker …  — воркер расчёта (так его запускает сборка)
  python main.py --demo-worker …      — демо-воркер без Blender
"""
import os
import sys

os.environ.setdefault("PYTHONUTF8", "1")
os.environ.setdefault("PYTHONIOENCODING", "utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def _run_worker(flag: str) -> int:
    argv = [a for a in sys.argv[1:] if a != flag]
    if flag == "--geometry-worker":
        from app.engine.worker import main as worker_main
        return worker_main(argv)
    from app.engine.fake_worker import main as demo_main
    return demo_main(argv)


def _setup_logging(extra_file=None) -> None:
    import logging
    from logging.handlers import RotatingFileHandler
    from app.paths import logs_dir

    fmt = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    handler = RotatingFileHandler(logs_dir() / "kiborto.log", maxBytes=2_000_000, backupCount=3,
                                  encoding="utf-8")
    handler.setFormatter(fmt)
    root = logging.getLogger()
    root.setLevel(logging.DEBUG if os.environ.get("KIBORTO_DEBUG") else logging.INFO)
    root.addHandler(handler)
    if extra_file:
        extra = logging.FileHandler(extra_file, mode="w", encoding="utf-8")
        extra.setFormatter(fmt)
        root.addHandler(extra)
    if sys.stderr:
        console = logging.StreamHandler()
        console.setLevel(logging.INFO)
        root.addHandler(console)


def _windows_console_utf8() -> None:
    if sys.platform != "win32":
        return
    try:
        import ctypes
        ctypes.windll.kernel32.SetConsoleOutputCP(65001)
        ctypes.windll.kernel32.SetConsoleCP(65001)
        # своя иконка на панели задач, а не иконка python.exe
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Kiborto.Shell")
    except Exception:
        pass
    for stream in (sys.stdout, sys.stderr):
        try:
            if stream and hasattr(stream, "reconfigure"):
                stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def main() -> int:
    for flag in ("--geometry-worker", "--demo-worker"):
        if flag in sys.argv:
            return _run_worker(flag)

    tour_dir = None
    if "--screenshot-tour" in sys.argv:
        i = sys.argv.index("--screenshot-tour")
        tour_dir = os.path.abspath(sys.argv[i + 1] if len(sys.argv) > i + 1 else "docs/screens")
        os.makedirs(tour_dir, exist_ok=True)
        from app.devtools.screenshot_tour import prepare_data_dir
        prepare_data_dir()

    _windows_console_utf8()
    _setup_logging(os.path.join(tour_dir, "tour.log") if tour_dir else None)
    if tour_dir:
        import faulthandler
        _watchdog = open(os.path.join(tour_dir, "hang_traceback.txt"), "w", encoding="utf-8")
        faulthandler.dump_traceback_later(240, exit=True, file=_watchdog)

    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication

    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)
    app.setApplicationName("Kiborto Shell")
    app.setOrganizationName("Kiborto")

    from app import __version__
    from app.ui.main_window import MainWindow
    from app.ui.theme import apply_theme

    app.setApplicationVersion(__version__)
    apply_theme(app)
    window = MainWindow()
    if tour_dir:
        from app.devtools.screenshot_tour import Tour
        window.resize(1440, 900)
        window.show()
        tour = Tour(window, tour_dir)
        tour.run()
    else:
        window.showMaximized()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
