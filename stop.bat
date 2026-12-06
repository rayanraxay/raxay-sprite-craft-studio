@echo off
echo NUKING SERVER ON PORT 5000...
echo.

REM Run as admin
>nul 2>&1 "%SYSTEMROOT%\system32\cacls.exe" "%SYSTEMROOT%\system32\config\system"

if '%errorlevel%' NEQ '0' (
    echo Requesting admin rights...
    goto UACPrompt
) else ( goto gotAdmin )

:UACPrompt
    echo Set UAC = CreateObject^("Shell.Application"^) > "%temp%\getadmin.vbs"
    echo UAC.ShellExecute "%~s0", "", "", "runas", 1 >> "%temp%\getadmin.vbs"
    "%temp%\getadmin.vbs"
    exit /B

:gotAdmin
    if exist "%temp%\getadmin.vbs" ( del "%temp%\getadmin.vbs" )

REM Now we have admin rights

echo Step 1: Killing by port...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :5000') do (
    echo Killing PID %%a
    taskkill /F /PID %%a
)

echo Step 2: Killing Python processes...
wmic process where "name like 'python%%'" delete 2>nul

echo Step 3: Using PowerShell to kill everything...
powershell -Command "
    $ports = @(5000);
    foreach($port in $ports) {
        $connections = Get-NetTCPConnection -LocalPort $port -ErrorAction SilentlyContinue;
        foreach($conn in $connections) {
            Stop-Process -Id $conn.OwningProcess -Force -ErrorAction SilentlyContinue;
            Write-Host 'Killed process' $conn.OwningProcess 'on port' $port;
        }
    }
    Get-Process python* -ErrorAction SilentlyContinue | Stop-Process -Force
"

echo.
echo ✓ SERVER COMPLETELY DESTROYED
echo.
pause