@echo off
title DukaanDost - Starting...
color 0A
echo.
echo  =====================================================
echo   DukaanDost - Voice AI Kirana Business Assistant
echo   Bolo apni dukaan se, sambhalo apna business!
echo  =====================================================
echo.

cd /d "%~dp0"

:: Kill any old process on port 8000
for /f "tokens=5" %%a in ('netstat -aon ^| findstr :8000 ^| findstr LISTENING 2^>nul') do (
    taskkill /F /PID %%a >nul 2>&1
)

:: Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Install Python 3.10+ and retry.
    pause
    exit /b 1
)

:: Check FastAPI / uvicorn
python -c "import fastapi, uvicorn" >nul 2>&1
if errorlevel 1 (
    echo [INFO] Installing required packages...
    pip install fastapi uvicorn pydantic pydantic-settings
)

echo [1/2] Starting DukaanDost Backend (port 8000)...
start "DukaanDost Backend" cmd /k "cd /d %~dp0 && python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload"

timeout /t 3 /nobreak >nul

echo [2/2] Opening DukaanDost in your browser...
start "" http://localhost:8000

echo.
echo  ✅  DukaanDost is running!
echo  🌐  Open: http://localhost:8000
echo  📖  API Docs: http://localhost:8000/docs
echo.
echo  To stop: Close the backend window or press Ctrl+C there.
echo.
pause
