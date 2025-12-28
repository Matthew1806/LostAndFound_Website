# BatStateU Lost & Found - Setup Script for Windows PowerShell
# This script sets up the entire project for local development on Windows

Write-Host "🎓 BatStateU Lost & Found - Setup Script (Windows)" -ForegroundColor Cyan
Write-Host "===================================================" -ForegroundColor Cyan

# Check Python version
Write-Host ""
Write-Host "✓ Checking Python installation..." -ForegroundColor Green
python --version

# Create virtual environment
Write-Host ""
Write-Host "✓ Creating virtual environment..." -ForegroundColor Green
python -m venv venv

# Activate virtual environment
Write-Host "✓ Activating virtual environment..." -ForegroundColor Green
& "venv\Scripts\Activate.ps1"

# Install dependencies
Write-Host ""
Write-Host "✓ Installing dependencies..." -ForegroundColor Green
python -m pip install --upgrade pip
pip install -r requirements.txt

# Create .env file if it doesn't exist
if (-not (Test-Path .env)) {
    Write-Host ""
    Write-Host "✓ Creating .env file..." -ForegroundColor Green
    Copy-Item .env.example .env
    Write-Host "⚠️  Please edit .env with your database and email credentials" -ForegroundColor Yellow
}

# Create directories
Write-Host ""
Write-Host "✓ Creating directories..." -ForegroundColor Green
New-Item -ItemType Directory -Force -Path "static\uploads" | Out-Null
New-Item -ItemType Directory -Force -Path "static\css" | Out-Null
New-Item -ItemType Directory -Force -Path "static\js" | Out-Null

# Display next steps
Write-Host ""
Write-Host "===================================================" -ForegroundColor Cyan
Write-Host "✅ Setup Complete!" -ForegroundColor Green
Write-Host "===================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "📝 Next steps:" -ForegroundColor Yellow
Write-Host ""
Write-Host "1. Edit .env file with your configuration:"
Write-Host "   - Set DATABASE_URL for PostgreSQL"
Write-Host "   - Set MAIL credentials for email"
Write-Host ""
Write-Host "2. Create PostgreSQL database:"
Write-Host "   psql -U postgres"
Write-Host "   CREATE DATABASE lost_and_found_dev;"
Write-Host "   \q"
Write-Host ""
Write-Host "3. Initialize database:"
Write-Host "   python"
Write-Host "   >>> from app import create_app, db"
Write-Host "   >>> app = create_app()"
Write-Host "   >>> with app.app_context():"
Write-Host "   ...     db.create_all()"
Write-Host "   >>> exit()"
Write-Host ""
Write-Host "4. Run development server:"
Write-Host "   python app.py"
Write-Host ""
Write-Host "5. Open browser and visit:"
Write-Host "   http://localhost:5000" -ForegroundColor Cyan
Write-Host ""
