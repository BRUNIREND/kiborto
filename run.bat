@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8

if exist ".venv\Scripts\python.exe" (set PY=.venv\Scripts\python.exe) else (set PY=python)
%PY% main.py
if errorlevel 1 (
    echo.
    echo [ОШИБКА] Не удалось запустить программу.
    echo Установите зависимости: %PY% -m pip install -r requirements.txt
    echo.
    pause
)
