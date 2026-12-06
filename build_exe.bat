@echo off
echo Installing PyInstaller...
pip install pyinstaller

echo.
echo Building RaxayStudio EXE...
pyinstaller RaxayStudio.spec

echo.
echo Build complete! You can find the executable in the 'dist' folder.
pause
