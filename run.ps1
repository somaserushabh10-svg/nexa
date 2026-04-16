# Polymorphic Vault - Quick Start Script (PowerShell)

Write-Host ""
Write-Host "╔════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║   🔐 POLYMORPHIC PERSONAL DATA VAULT - QUICK START     ║" -ForegroundColor Cyan
Write-Host "╚════════════════════════════════════════════════════════╝" -ForegroundColor Cyan
Write-Host ""

# Check if Python is installed
Write-Host "🔍 Checking Python installation..." -ForegroundColor Yellow

$pythonVersion = python --version 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ ERROR: Python is not installed or not in PATH" -ForegroundColor Red
    Write-Host ""
    Write-Host "Please install Python from: https://www.python.org/downloads/" -ForegroundColor Yellow
    Write-Host "Make sure to check 'Add Python to PATH' during installation" -ForegroundColor Yellow
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host "✓ Python found: $pythonVersion" -ForegroundColor Green

# Create vault directories
Write-Host ""
Write-Host "📁 Creating vault storage directories..." -ForegroundColor Yellow

$vaultDirs = @(
    "vaults",
    "vaults\primary",
    "vaults\secondary",
    "vaults\tertiary",
    "vaults\quaternary"
)

foreach ($dir in $vaultDirs) {
    if (!(Test-Path $dir)) {
        New-Item -ItemType Directory -Path $dir -Force | Out-Null
    }
}

Write-Host "✓ Vault directories ready" -ForegroundColor Green

# Install dependencies
Write-Host ""
Write-Host "📦 Installing Python dependencies..." -ForegroundColor Yellow
Write-Host "   (This may take a minute on first run)" -ForegroundColor Gray

pip install -r requirements.txt

if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "❌ Failed to install dependencies" -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host "✓ Dependencies installed" -ForegroundColor Green

# Start server
Write-Host ""
Write-Host "🚀 Starting Polymorphic Vault Server..." -ForegroundColor Cyan
Write-Host ""
Write-Host "╔════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║   Server running at: http://localhost:5000             ║" -ForegroundColor Cyan
Write-Host "║   Demo credentials:                                    ║" -ForegroundColor Cyan
Write-Host "║   - Username: demo                                     ║" -ForegroundColor Cyan
Write-Host "║   - Password: demo123                                  ║" -ForegroundColor Cyan
Write-Host "║   - TOTP: any 6 digits                                 ║" -ForegroundColor Cyan
Write-Host "║                                                        ║" -ForegroundColor Cyan
Write-Host "║   Open in browser:                                     ║" -ForegroundColor Cyan
Write-Host "║   file:///c:/Users/RISHABH%20SOMASE/OneDrive/Desktop  ║" -ForegroundColor Cyan
Write-Host "║   /nexa/index.html                                     ║" -ForegroundColor Cyan
Write-Host "║                                                        ║" -ForegroundColor Cyan
Write-Host "║   Press Ctrl+C to stop the server                     ║" -ForegroundColor Cyan
Write-Host "╚════════════════════════════════════════════════════════╝" -ForegroundColor Cyan
Write-Host ""

python server.py

Read-Host "Press Enter to exit"
