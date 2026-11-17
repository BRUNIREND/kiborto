#!/bin/bash
# ============================================================
#  Сборка Kiborto для macOS на Apple Silicon (M1/M2/M3/M4)
#  Нужно: Mac на M-процессоре, Python 3.13 (python.org или brew install python@3.13)
#  Запуск:  ./build_mac.sh
#  Результат: release/Kiborto-macos-arm64.zip (внутри Kiborto.app)
# ============================================================
set -euo pipefail
cd "$(dirname "$0")"
WORK="${WORK:-$HOME/Library/Caches/KibortoBuild}"
LOG="$PWD/build_mac_log.txt"
mkdir -p "$WORK" release
exec > >(tee "$LOG") 2>&1
echo "[$(date)] Сборка Kiborto для macOS"

if [ "$(uname -m)" != "arm64" ]; then
  echo "ВНИМАНИЕ: это не Apple Silicon ($(uname -m)) — сборка получится под текущую архитектуру"
fi

PYBASE="${PYBASE:-}"
for c in python3.13 /Library/Frameworks/Python.framework/Versions/3.13/bin/python3 /opt/homebrew/bin/python3.13; do
  if [ -z "$PYBASE" ] && command -v "$c" >/dev/null 2>&1; then PYBASE="$(command -v "$c")"; fi
done
[ -n "$PYBASE" ] || { echo "Нужен Python 3.13: brew install python@3.13"; exit 1; }
echo "Python: $PYBASE ($("$PYBASE" -c 'import platform; print(platform.machine())'))"

[ -x "$WORK/venv/bin/python" ] || "$PYBASE" -m venv "$WORK/venv"
PY="$WORK/venv/bin/python"

"$PY" -m pip install --disable-pip-version-check -q --upgrade pip
"$PY" -m pip install --disable-pip-version-check -r requirements.txt pyinstaller
"$PY" -m pip install --disable-pip-version-check -r requirements-engine.txt \
  || echo "ВНИМАНИЕ: bpy не установился — сборка будет без встроенного Blender"

"$PY" -m pytest -q tests
"$PY" -m PyInstaller --noconfirm --clean --log-level WARN \
  --workpath "$WORK/build" --distpath "$WORK/dist" kiborto.spec

APP="$WORK/dist/Kiborto.app"
# Подпись «ad-hoc»: без сертификата Apple, но macOS на M-процессорах требует хоть какую-то подпись
codesign --force --deep --sign - "$APP"
codesign --verify --deep --strict "$APP" && echo "Подпись в порядке"

rm -f release/Kiborto-macos-arm64.zip
ditto -c -k --keepParent "$APP" release/Kiborto-macos-arm64.zip
echo "[$(date)] ГОТОВО: release/Kiborto-macos-arm64.zip"
echo "Первый запуск на другом Mac: правый клик по Kiborto.app → «Открыть»"
echo "(или: xattr -dr com.apple.quarantine /Applications/Kiborto.app)"
