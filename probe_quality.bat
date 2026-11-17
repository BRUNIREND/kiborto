@echo off
rem Пробник качества превью: результат в docs\screens\probe.txt
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONUTF8=1
if exist ".venv\Scripts\python.exe" (set PY=.venv\Scripts\python.exe) else (if exist "C:\Python313\python.exe" (set PY=C:\Python313\python.exe) else (set PY=python))
"%PY%" -m app.devtools.probe_quality > docs\screens\probe_run.txt 2>&1
