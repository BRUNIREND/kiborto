@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8

rem Окружение из `uv sync` (.venv в папке проекта); если его нет — системный Python
if exist ".venv\Scripts\python.exe" (set PY=.venv\Scripts\python.exe) else (set PY=python)
%PY% main.py
if errorlevel 1 (
    echo.
    echo [ОШИБКА] Не удалось запустить программу.
    echo Установите зависимости: uv sync   ^(uv: https://docs.astral.sh/uv/^)
    echo.
    pause
)
