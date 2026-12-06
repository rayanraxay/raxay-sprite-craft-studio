@echo off
echo Stopping Raxay Studio server...
echo.

REM Kill any running Python processes
taskkill /F /IM python.exe /T >nul 2>&1

REM Kill the main.exe specifically
taskkill /F /IM main.exe /T >nul 2>&1

echo Server processes terminated.
echo.
pause