@echo off
rem ============================================================
rem  Сборка Kiborto для Windows x64
rem  Окружение и промежуточные файлы — в %LOCALAPPDATA%\KibortoBuild
rem  (вне OneDrive), готовый архив — в release\Kiborto-win-x64.zip
rem  Журнал: build_win_log.txt
rem ============================================================
setlocal
chcp 65001 >nul
cd /d "%~dp0"
if not defined WORK set "WORK=%LOCALAPPDATA%\KibortoBuild"
set "LOG=%~dp0build_win_log.txt"
set PYTHONUTF8=1
if not exist "%WORK%" mkdir "%WORK%"
> "%LOG%" echo [%date% %time%] Сборка Kiborto для Windows

rem PYBASE можно задать заранее (так делает GitHub Actions)
if not defined PYBASE if exist "C:\Python313\python.exe" set "PYBASE=C:\Python313\python.exe"
if not defined PYBASE (
  py -3.13 -c "import sys; print(sys.executable)" > "%WORK%\py.txt" 2>nul
  if not errorlevel 1 set /p PYBASE=<"%WORK%\py.txt"
)
if not defined PYBASE (
  echo Нужен Python 3.13: https://www.python.org/downloads/ >> "%LOG%"
  goto fail
)
echo Python: %PYBASE% >> "%LOG%"

if not exist "%WORK%\venv\Scripts\python.exe" (
  echo [%time%] Создаю окружение сборки >> "%LOG%"
  "%PYBASE%" -m venv "%WORK%\venv" >> "%LOG%" 2>&1 || goto fail
)
set "PY=%WORK%\venv\Scripts\python.exe"

echo [%time%] Ставлю зависимости >> "%LOG%"
"%PY%" -m pip install --disable-pip-version-check -q --upgrade pip >> "%LOG%" 2>&1
"%PY%" -m pip install --disable-pip-version-check -r requirements.txt pyinstaller >> "%LOG%" 2>&1 || goto fail
echo [%time%] Ставлю Blender как модуль (bpy, ~350 МБ) >> "%LOG%"
"%PY%" -m pip install --disable-pip-version-check -r requirements-engine.txt >> "%LOG%" 2>&1
if errorlevel 1 echo ВНИМАНИЕ: bpy не установился - сборка будет без встроенного Blender >> "%LOG%"

echo [%time%] Тесты >> "%LOG%"
"%PY%" -m pytest -q tests >> "%LOG%" 2>&1 || goto fail

echo [%time%] PyInstaller >> "%LOG%"
"%PY%" -m PyInstaller --noconfirm --clean --log-level WARN --workpath "%WORK%\build" --distpath "%WORK%\dist" kiborto.spec >> "%LOG%" 2>&1 || goto fail

echo [%time%] Архив >> "%LOG%"
if not exist release mkdir release
if exist "release\Kiborto-win-x64.zip" del /q "release\Kiborto-win-x64.zip"
tar -a -c -f "release\Kiborto-win-x64.zip" -C "%WORK%\dist" Kiborto >> "%LOG%" 2>&1 || goto fail

echo [%date% %time%] ГОТОВО: release\Kiborto-win-x64.zip >> "%LOG%"
echo Папка программы: %WORK%\dist\Kiborto >> "%LOG%"
goto end
:fail
echo [%date% %time%] ОШИБКА СБОРКИ - подробности выше >> "%LOG%"
endlocal
exit /b 1
:end
endlocal
