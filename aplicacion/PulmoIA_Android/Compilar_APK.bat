@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Compilar_APK.ps1"
if errorlevel 1 echo La compilacion no se completo. Lee el error anterior.
pause
