@echo off
rem Фототур: приложение само проходит по экранам и сохраняет скриншоты в docs\screens
chcp 65001 >nul
cd /d "%~dp0..\.."
if not exist logs mkdir logs
set PYTHONUTF8=1
set KIBORTO_DEBUG=1
if exist ".venv\Scripts\python.exe" (set PY=.venv\Scripts\python.exe) else (if exist "C:\Python313\python.exe" (set PY=C:\Python313\python.exe) else (set PY=python))
"%PY%" main.py --screenshot-tour docs\screens > logs\screenshot_tour.txt 2>&1
