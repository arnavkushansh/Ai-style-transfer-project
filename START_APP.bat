@echo off
echo ============================================
echo   AI Style Transfer App — Windows Launcher
echo ============================================
echo.

REM Check Python
python --version > nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python not found! Install from https://python.org
    pause
    exit /b 1
)

REM Check Node
node --version > nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Node.js not found! Install from https://nodejs.org
    pause
    exit /b 1
)

echo [1/3] Activating virtual environment...
call venv\Scripts\activate.bat
if %errorlevel% neq 0 (
    echo ERROR: venv not found. Run setup first:
    echo   python -m venv venv
    echo   venv\Scripts\activate
    echo   pip install -r requirements.txt
    pause
    exit /b 1
)

echo [2/3] Starting FastAPI backend on port 8000...
start "Style Transfer Backend" cmd /k "cd /d %~dp0 && venv\Scripts\activate && cd backend && uvicorn main:app --reload --port 8000"

echo Waiting 4 seconds for backend to start...
timeout /t 4 /nobreak > nul

echo [3/3] Starting React frontend on port 3000...
start "Style Transfer Frontend" cmd /k "cd /d %~dp0\frontend && npm start"

echo.
echo ============================================
echo   App launching!
echo   Backend:  http://localhost:8000
echo   Frontend: http://localhost:3000
echo   API Docs: http://localhost:8000/docs
echo ============================================
echo.
echo Press any key to open the app in browser...
pause > nul
start http://localhost:3000
