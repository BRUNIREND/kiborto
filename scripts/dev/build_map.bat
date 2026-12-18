@echo off
rem Пересобрать карту проекта: docs\map\CODEMAP.md, graph.html, graph.json, GRAPH_REPORT.md
rem Нужен только Python, без интернета.
chcp 65001 >nul
setlocal
cd /d "%~dp0..\.."
where uv >nul 2>nul && (uv run --no-sync python scripts\dev\build_map.py) || (python scripts\dev\build_map.py)
if errorlevel 1 (echo Не получилось, смотри текст выше. & pause & exit /b 1)
start "" "docs\map\graph.html"
