
@echo off
cd /d "%~dp0"

title SignBridge AI Pro

if not exist "venv\Scripts\python.exe" (
    echo Virtual environment not found.
    pause
    exit /b 1
)

"venv\Scripts\python.exe" launcher.py

if errorlevel 1 pause
