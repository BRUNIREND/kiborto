# -*- coding: utf-8 -*-
"""
Точка входа — запуск приложения «Генератор гильзы».
"""
import sys
import os
import tempfile

# ── Принудительно UTF-8 для всего приложения ──────────────────────────
os.environ["PYTHONUTF8"] = "1"
os.environ["PYTHONIOENCODING"] = "utf-8"

# Предотвращаем ошибку с непишущейся директорией .matplotlib на Windows
mpl_dir = os.path.join(tempfile.gettempdir(), "matplotlib_gilza")
os.makedirs(mpl_dir, exist_ok=True)
os.environ["MPLCONFIGDIR"] = mpl_dir

if sys.platform == "win32":
    # Переключаем консоль Windows на UTF-8 (кодовая страница 65001)
    try:
        import ctypes
        ctypes.windll.kernel32.SetConsoleOutputCP(65001)
        ctypes.windll.kernel32.SetConsoleCP(65001)
    except Exception:
        pass

    # Перенастраиваем stdout/stderr на безопасный UTF-8 с errors='replace'
    try:
        if sys.stdout and hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        if sys.stderr and hasattr(sys.stderr, "reconfigure"):
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# Добавляем папку проекта в PYTHONPATH
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PySide6.QtWidgets import QApplication
from app.ui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Генератор гильзы")
    app.setApplicationVersion("1.0.0")

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
