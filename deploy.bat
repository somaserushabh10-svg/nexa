@echo off
REM Polymorphic Vault - Production Deployment (Windows)

echo.
echo ╔═══════════════════════════════════════════════════════╗
echo ║   🔐 POLYMORPHIC VAULT - PRODUCTION DEPLOYMENT       ║
echo ╚═══════════════════════════════════════════════════════╝
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python not found. Please install Python 3.11+
    pause
    exit /b 1
)

echo ✅ Python found
python --version

REM Create virtual environment
echo.
echo 🔄 Setting up virtual environment...
if not exist venv (
    python -m venv venv
    echo ✅ Virtual environment created
) else (
    echo ✅ Virtual environment already exists
)

REM Activate virtual environment
call venv\Scripts\activate.bat
if errorlevel 1 (
    echo ❌ Failed to activate virtual environment
    pause
    exit /b 1
)

echo ✅ Virtual environment activated

REM Install dependencies
echo.
echo 📦 Installing dependencies...
pip install -r requirements_production.txt -q
if errorlevel 1 (
    echo ❌ Failed to install dependencies
    pause
    exit /b 1
)

echo ✅ Dependencies installed

REM Create .env file
if not exist .env (
    echo.
    echo ⚠️  Creating .env file from template...
    copy .env.example .env
    echo ❌ Please edit .env file with your configuration!
    echo    Edit: notepad .env
    pause
    exit /b 1
) else (
    echo ✅ .env file found
)

REM Create storage directories
echo.
echo 📁 Creating vault storage directories...
for %%D in (primary secondary tertiary quaternary) do (
    if not exist "vaults\%%D" mkdir "vaults\%%D"
)
echo ✅ Storage directories created

REM Database initialization
echo.
setlocal enabledelayedexpansion
set /p init_db="Initialize database? (y/n): "
if /i "!init_db!"=="y" (
    echo 🔄 Initializing database...
    python db_init.py init
    if errorlevel 1 (
        echo ❌ Database initialization failed
        pause
        exit /b 1
    )
    echo ✅ Database initialized
)

REM Start application
echo.
set /p start_app="Start Flask application? (y/n): "
if /i "!start_app!"=="y" (
    echo.
    echo 🚀 Starting Flask application...
    echo.
    echo ╔═══════════════════════════════════════════════════════╗
    echo ║   Server starting at http://localhost:5000           ║
    echo ║   Press Ctrl+C to stop                               ║
    echo ╚═══════════════════════════════════════════════════════╝
    echo.
    python app_production.py
) else (
    echo.
    echo 📝 To start the application later, run:
    echo    venv\Scripts\activate.bat
    echo    python app_production.py
    pause
)
