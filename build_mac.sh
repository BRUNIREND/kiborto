#!/bin/bash
# Сборка Kiborto.app для macOS (Apple Silicon)
set -e
cd "$(dirname "$0")"
PY=${PY:-.venv/bin/python}
[ -x "$PY" ] || PY=python3
"$PY" -m pip install pyinstaller
"$PY" -m PyInstaller --noconfirm --clean kiborto.spec
echo "Готово: dist/Kiborto.app"
