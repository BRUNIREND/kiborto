#!/bin/bash
# =============================================================
#  Сборка macOS .app для «Генератор гильзы»
#  Оптимизировано под Apple Silicon: M1 / M2 / M3 / M4 (arm64)
#  Запускать на macOS с Python 3.11+
# =============================================================

set -e

echo ""
echo "🦺 Сборка Генератора гильзы для macOS (Apple Silicon arm64)"
echo "============================================================"

# --- Проверка архитектуры ---
ARCH=$(uname -m)
echo "Архитектура: $ARCH"
if [ "$ARCH" != "arm64" ]; then
    echo "⚠️  Внимание: это не Apple Silicon (arm64)!"
    echo "   Сборка будет для архитектуры: $ARCH"
    echo "   Для M4 нужно запускать нативно на Mac с Apple Silicon."
    read -p "Продолжить? (y/n): " confirm
    [ "$confirm" != "y" ] && exit 1
fi

# --- Проверка Python ---
# Важно: использовать arm64-версию Python, не Rosetta
PYTHON=$(which python3 || which python)
PYTHON_ARCH=$(python3 -c "import platform; print(platform.machine())")
echo "Python: $($PYTHON --version)  arch: $PYTHON_ARCH"

if [ "$PYTHON_ARCH" != "arm64" ]; then
    echo ""
    echo "❌ Python запущен через Rosetta (x86_64), нужен нативный arm64."
    echo "   Установи через brew (нативный для Apple Silicon):"
    echo "   /bin/bash -c \"\$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)\""
    echo "   brew install python@3.11"
    echo ""
    echo "   Или через pyenv:"
    echo "   arch -arm64 pyenv install 3.11"
    exit 1
fi

PY_MINOR=$($PYTHON -c "import sys; print(sys.version_info.minor)")
if [ "$PY_MINOR" -lt 10 ]; then
    echo "❌ Нужен Python 3.10+. Текущий: $($PYTHON --version)"
    exit 1
fi

# --- Создаём виртуальное окружение ---
echo ""
echo "📦 Создаём виртуальное окружение (.venv_m4)..."
$PYTHON -m venv .venv_m4
source .venv_m4/bin/activate

# Убеждаемся что pip сам arm64
PIP_ARCH=$(python -c "import platform; print(platform.machine())")
echo "pip arch: $PIP_ARCH"

# --- Устанавливаем зависимости (arm64-версии) ---
echo ""
echo "📥 Устанавливаем зависимости (arm64)..."
pip install --upgrade pip --quiet

# Устанавливаем с явным указанием платформы
pip install \
    "PySide6>=6.5" \
    "pyvista>=0.40" \
    "pyvistaqt>=0.10" \
    "numpy>=1.24" \
    "scipy>=1.10" \
    "numpy-stl>=2.17" \
    "pyinstaller>=5.13" \
    --quiet

echo "✅ Зависимости установлены"

# Проверяем VTK
python -c "import vtk; print('VTK:', vtk.vtkVersion.GetVTKVersion())"

# --- Собираем .app ---
echo ""
echo "🔨 Собираем .app бандл (arm64)..."
pyinstaller gilza_mac.spec \
    --noconfirm \
    --clean \
    --log-level WARN

# --- Проверяем архитектуру результата ---
APP_PATH="dist/Gilza.app"
if [ -d "$APP_PATH" ]; then
    BIN_PATH="$APP_PATH/Contents/MacOS/Gilza"
    if [ -f "$BIN_PATH" ]; then
        BIN_ARCH=$(lipo -archs "$BIN_PATH" 2>/dev/null || file "$BIN_PATH" | grep -o 'arm64\|x86_64')
        echo "✅ Бинарь собран для: $BIN_ARCH"
    fi

    SIZE=$(du -sh "$APP_PATH" | cut -f1)
    echo ""
    echo "✅ Сборка успешна!"
    echo "📁 Приложение: $(pwd)/$APP_PATH"
    echo "📦 Размер: $SIZE"
    echo ""
    echo "Запуск для проверки:"
    echo "  open $APP_PATH"
    echo ""
    echo "Или перетащи Gilza.app в папку /Applications"
else
    echo "❌ Сборка не удалась."
    exit 1
fi
