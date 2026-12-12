@echo off
rem Проверка собранной программы: фототур в docs\screens_build
setlocal
chcp 65001 >nul
cd /d "%~dp0"
if not defined WORK set "WORK=%LOCALAPPDATA%\KibortoBuild"
set "EXE=%WORK%\dist\Kiborto\Kiborto.exe"
if not exist "%EXE%" (
  echo Сначала запустите build_win.bat > test_build_log.txt
  goto end
)
echo [%date% %time%] Проверка %EXE% > test_build_log.txt
"%EXE%" --screenshot-tour "%~dp0docs\screens_build"
echo [%date% %time%] Код выхода %errorlevel% >> test_build_log.txt
:end
endlocal
