
@echo off
setlocal
cd /d "%~dp0"

title SignBridge AI Pro - Website Launcher

echo ==========================================
echo         SIGNBRIDGE AI PRO
echo         FULL STACK AI PLATFORM
echo ==========================================
echo.

if not exist "venv\Scripts\python.exe" (
    echo ERROR: Python virtual environment not found.
    pause
    exit /b 1
)

if not exist "frontend\package.json" (
    echo ERROR: Frontend folder not found.
    pause
    exit /b 1
)

if not exist "frontend\node_modules" (
    echo ERROR: Frontend dependencies not installed.
    echo Run npm install inside the frontend folder.
    pause
    exit /b 1
)

where npm >nul 2>&1

if errorlevel 1 (
    echo ERROR: Node.js or npm not found.
    pause
    exit /b 1
)

echo Starting FastAPI Backend...

start "SignBridge Backend" /D "%~dp0" cmd /k venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000

echo Starting React Frontend...

start "SignBridge Frontend" /D "%~dp0frontend" cmd /k npm run dev -- --host 127.0.0.1 --port 5173 --strictPort

echo Waiting for application startup...

powershell -NoProfile -Command "$ok=$false; for($i=0;$i -lt 60;$i++){try{$b=Invoke-WebRequest -UseBasicParsing 'http://127.0.0.1:8000/api/health' -TimeoutSec 2; $f=Invoke-WebRequest -UseBasicParsing 'http://127.0.0.1:5173/' -TimeoutSec 2; if($b.StatusCode -eq 200 -and $f.StatusCode -eq 200){$ok=$true;break}}catch{}; Start-Sleep -Seconds 1}; if(-not $ok){exit 1}"

if errorlevel 1 (
    echo.
    echo ERROR: Application startup could not be verified.
    echo Check the backend and frontend terminal windows.
    pause
    exit /b 1
)

echo.
echo Backend and frontend are responding.
echo Opening SignBridge AI Pro...

start "" "http://127.0.0.1:5173/"

echo.
echo ==========================================
echo Website: http://127.0.0.1:5173
echo Backend: http://127.0.0.1:8000
echo API Docs: http://127.0.0.1:8000/docs
echo ==========================================
echo.
echo Keep the backend and frontend windows open.
echo Press CTRL+C in each server window to stop it.
echo.

pause
endlocal
