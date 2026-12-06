@echo off
TITLE Raxay Studio

REM Change to the script's directory
cd /d "%~dp0"

echo ========================================
echo   RAXAY STUDIO
echo ========================================
echo Starting server...
echo.
echo Server will be available at: http://localhost:5000
echo.
echo Data will be saved in: %CD%\instance
echo.
echo To stop the server:
echo  - Close this window (click X), OR
echo  - Press Ctrl+C then Y
echo.

REM Check if RaxayStudio.exe exists
if exist "dist\RaxayStudio.exe" (
    echo Starting application...
    echo.
    dist\RaxayStudio.exe
) else if exist "dist\main.exe" (
    echo Starting application...
    echo.
    dist\main.exe
) else (
    echo ERROR: Cannot find executable in dist\
    echo Please make sure the executable was built correctly.
    pause
    exit /b 1
)

echo.
echo Server stopped.
echo.
pause