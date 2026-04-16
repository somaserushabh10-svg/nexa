@echo off
REM Polymorphic Vault - Quick Start Script

echo.
echo ╔════════════════════════════════════════════════════════╗
echo ║   🔐 POLYMORPHIC PERSONAL DATA VAULT - QUICK START     ║
echo ╚════════════════════════════════════════════════════════╝
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ ERROR: Python is not installed or not in PATH
    echo.
    echo Please install Python from: https://www.python.org/downloads/
    echo Make sure to check "Add Python to PATH" during installation
    pause
    exit /b 1
)

echo ✓ Python found
python --version

REM Create vault directories
echo.
echo 📁 Creating vault storage directories...
if not exist "vaults" mkdir vaults
if not exist "vaults\primary" mkdir vaults\primary
if not exist "vaults\secondary" mkdir vaults\secondary
if not exist "vaults\tertiary" mkdir vaults\tertiary
if not exist "vaults\quaternary" mkdir vaults\quaternary
echo ✓ Vault directories ready

REM Install dependencies
echo.
echo 📦 Installing Python dependencies...
pip install -r requirements.txt

if errorlevel 1 (
    echo.
    echo ❌ Failed to install dependencies
    pause
    exit /b 1
)

echo ✓ Dependencies installed

REM Start server
echo.
echo 🚀 Starting Polymorphic Vault Server...
echo.
echo ╔════════════════════════════════════════════════════════╗
echo ║   Server running at: http://localhost:5000             ║
echo ║   Demo credentials:                                    ║
echo ║   - Username: demo                                     ║
echo ║   - Password: demo123                                  ║
echo ║   - TOTP: any 6 digits                                 ║
echo ║                                                        ║
echo ║   Open in browser:                                     ║
echo ║   file:///c:/Users/RISHABH%20SOMASE/OneDrive/Desktop  ║
echo ║   /nexa/index.html                                     ║
echo ║                                                        ║
echo ║   Press Ctrl+C to stop the server                     ║
echo ╚════════════════════════════════════════════════════════╝
echo.

python server.py

pause
