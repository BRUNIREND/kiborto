@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"

echo.
echo ===================================
echo   Building Gilza for Windows (.exe)
echo ===================================
echo.

pip install pyinstaller --quiet

echo Running PyInstaller...
pyinstaller gilza_win.spec --noconfirm --clean --log-level WARN

if exist "dist\Gilza\Gilza.exe" (
    echo.
    echo [OK] Build completed!
    echo Output directory: dist\Gilza\
    echo Executable: dist\Gilza\Gilza.exe
) else (
    echo.
    echo [ERROR] Build failed! Check messages above.
)
pause
