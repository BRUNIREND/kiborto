@echo off
rem Запуск с демо-движком (без Blender) - только для проверки интерфейса
setlocal
set KIBORTO_ENGINE=demo
call "%~dp0..\..\run.bat"
