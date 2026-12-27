@echo off
setlocal enabledelayedexpansion
title PureMeadow Dairy Farm - Launcher

cd /d "%~dp0"

:: Detect Python
set "PY_CMD="
where python >nul 2>nul
if %errorlevel%==0 (
    python -c "import sys; print(sys.version)" >nul 2>nul
    if !errorlevel!==0 set "PY_CMD=python"
)
if not defined PY_CMD (
    where py >nul 2>nul
    if %errorlevel%==0 (
        py -c "import sys; print(sys.version)" >nul 2>nul
        if !errorlevel!==0 set "PY_CMD=py"
    )
)
if not defined PY_CMD (
    if exist "C:\ProgramData\anaconda3\python.exe" (
        set "PY_CMD=C:\ProgramData\anaconda3\python.exe"
    )
)

if not defined PY_CMD (
    echo [ERROR] Python not found. Run setup.bat first.
    pause
    exit /b 1
)

if not exist "frontend\node_modules" (
    echo [INFO] frontend\node_modules missing. Running setup.bat first...
    call "%~dp0setup.bat"
)

:: Check MongoDB service - optional, backend auto-falls back to mongomock if unavailable
sc query MongoDB | findstr /I "RUNNING" >nul 2>nul
if %errorlevel% neq 0 (
    echo [INFO] Local MongoDB service not running - backend will auto-start in built-in fallback mode using mongomock.
)

echo Starting PureMeadow FastAPI Backend on http://127.0.0.1:8000 ...
start "PureMeadow Backend (FastAPI)" cmd /k "cd /d ""%~dp0backend"" && ""%PY_CMD%"" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload"

echo Starting PureMeadow Angular Frontend on http://localhost:4200 ...
start "PureMeadow Frontend (Angular)" cmd /k "cd /d ""%~dp0frontend"" && npm start"

echo.
echo Waiting 6 seconds before opening browser...
timeout /t 6 /nobreak >nul
start "" "http://localhost:4200"

echo.
echo ========================================================
echo   PureMeadow Dairy Farm is starting up!
echo   Frontend : http://localhost:4200
echo   API Docs : http://127.0.0.1:8000/docs
echo.
echo   Demo Logins:
echo     Admin       : admin@puremeadow.com       / Admin@123
echo     Storekeeper : storekeeper@puremeadow.com / Store@123
echo     Customer    : customer@puremeadow.com    / Customer@123
echo ========================================================
echo.
pause
