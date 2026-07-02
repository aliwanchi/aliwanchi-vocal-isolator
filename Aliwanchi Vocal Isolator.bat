@echo off
cd /d "%~dp0"
if not exist "venv\Scripts\pythonw.exe" (
    echo.
    echo   Kurulum bulunamadi.
    echo   Once "kurulum.bat" dosyasini calistirin.
    echo.
    pause
    exit /b 1
)
start "" "venv\Scripts\pythonw.exe" "app.py"
