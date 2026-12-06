@echo off
if "%1"=="hidden" goto :hidden

REM Re-launch this script with hidden console
powershell -window hidden -Command "Start-Process '%~f0' -ArgumentList 'hidden' -WindowStyle Hidden"
exit /b

:hidden
REM This part runs in hidden mode

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    msg * "ERROR: Python is not installed or not in PATH. Please install Python 3.7 or higher."
    exit /b 1
)

REM Install packages quietly
pip install -r requirements.txt >nul 2>&1

REM Start Flask server
start /B python run.py

REM Wait for server to start
timeout /t 3 /nobreak >nul

REM Open in browser (prefer existing Chrome)
tasklist | find /i "chrome.exe" >nul
if %errorlevel%==0 (
    REM Chrome is running, open new tab
    start chrome.exe "http://localhost:5000"
) else (
    REM Open default browser
    start "" "http://localhost:5000"
)

REM Keep script running in background
:keep_alive
timeout /t 3600 /nobreak >nul
goto :keep_alive