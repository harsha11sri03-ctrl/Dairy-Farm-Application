@echo off
setlocal enabledelayedexpansion
title PureMeadow Dairy Farm - Dependency Setup

echo ========================================================
echo   PureMeadow Milk Dairy Farm Management - Setup Wizard
echo ========================================================
echo.

cd /d "%~dp0"

:: 1. Detect Python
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
    echo [ERROR] Python 3.10+ was not found on your system.
    echo Please install Python from https://www.python.org/downloads/
    echo ^(Check "Add python.exe to PATH" during installation.^)
    echo.
    pause
    exit /b 1
)

echo [OK] Found Python: %PY_CMD%
%PY_CMD% --version
echo.

:: 2. Detect Node.js & npm
where node >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] Node.js was not found on your system.
    echo Please install Node.js LTS from https://nodejs.org/
    echo.
    pause
    exit /b 1
)
where npm >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] npm was not found on your system.
    echo Please reinstall Node.js LTS from https://nodejs.org/
    echo.
    pause
    exit /b 1
)
echo [OK] Found Node.js:
node -v
echo [OK] Found npm:
call npm -v
echo.

:: 3. Ensure backend\.env exists
if not exist "backend\.env" (
    if exist "backend\.env.example" (
        copy "backend\.env.example" "backend\.env" >nul
        echo [OK] Created backend\.env from .env.example
    )
) else (
    echo [OK] backend\.env already exists
)
echo.

:: 4. Install Python backend dependencies
echo [1/2] Installing Python backend packages from backend\requirements.txt...
%PY_CMD% -m pip install --upgrade pip
%PY_CMD% -m pip install -r backend\requirements.txt
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Failed to install Python dependencies.
    pause
    exit /b 1
)
echo [OK] Backend dependencies installed!
echo.

:: 5. Install Angular frontend dependencies
echo [2/2] Installing Angular frontend packages (npm install)...
pushd frontend
call npm install --no-audit --no-fund
if %errorlevel% neq 0 (
    popd
    echo.
    echo [ERROR] Failed to install frontend dependencies.
    pause
    exit /b 1
)
popd
echo [OK] Frontend dependencies installed!
echo.

:: 6. Check MongoDB connectivity
echo Checking MongoDB status on 127.0.0.1:27017...
sc query MongoDB | findstr /I "RUNNING" >nul 2>nul
if %errorlevel%==0 (
    echo [OK] MongoDB Windows service is RUNNING.
) else (
    echo [NOTE] MongoDB service does not appear to be running right now.
    echo        If you have MongoDB Community Server installed, start it with:
    echo          net start MongoDB
    echo        Or download it from: https://www.mongodb.com/try/download/community
)

echo.
echo ========================================================
echo   Setup Complete!
echo   Run "start.bat" to launch the backend and frontend.
echo ========================================================
echo.
pause
