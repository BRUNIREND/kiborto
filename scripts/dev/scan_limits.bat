@echo off
rem Поиск безопасных границ параметров на модели: результат в logs\scan_limits.txt (10-20 минут)
chcp 65001 >nul
cd /d "%~dp0..\.."
if not exist logs mkdir logs
set PYTHONUTF8=1
if exist ".venv\Scripts\python.exe" (set PY=.venv\Scripts\python.exe) else (if exist "C:\Python313\python.exe" (set PY=C:\Python313\python.exe) else (set PY=python))
"%PY%" -m app.devtools.scan_limits > logs\scan_run.txt 2>&1
