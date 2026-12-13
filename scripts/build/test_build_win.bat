@echo off
rem Проверка собранной программы: фототур в docs\screens_build
setlocal
chcp 65001 >nul
cd /d "%~dp0..\.."
if not exist logs mkdir logs
if not defined WORK set "WORK=%LOCALAPPDATA%\KibortoBuild"
set "EXE=%WORK%\dist\Kiborto\Kiborto.exe"
if not exist "%EXE%" (
  echo Сначала запустите scripts\build\build_win.bat > logs\test_build_log.txt
  goto end
)
echo [%date% %time%] Проверка %EXE% > logs\test_build_log.txt
"%EXE%" --screenshot-tour "%CD%\docs\screens_build"
echo [%date% %time%] Код выхода %errorlevel% >> logs\test_build_log.txt
:end
endlocal
