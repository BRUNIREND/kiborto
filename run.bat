@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8

python main.py
if errorlevel 1 (
    echo.
    echo [ERROR] Failed to run main.py
    echo Please make sure dependencies are installed:
    echo pip install -r requirements.txt
    echo.
    pause
)
