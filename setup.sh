#!/bin/bash
# BatStateU Lost & Found - Development Setup Script
# This script sets up the entire project for local development

echo "🎓 BatStateU Lost & Found - Setup Script"
echo "=========================================="

# Check Python version
echo ""
echo "✓ Checking Python installation..."
python3 --version

# Create virtual environment
echo ""
echo "✓ Creating virtual environment..."
python3 -m venv venv

# Activate virtual environment
echo "✓ Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo ""
echo "✓ Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo ""
    echo "✓ Creating .env file..."
    cp .env.example .env
    echo "⚠️  Please edit .env with your database and email credentials"
fi

# Create directories
echo ""
echo "✓ Creating directories..."
mkdir -p static/uploads
mkdir -p static/css
mkdir -p static/js

# Display next steps
echo ""
echo "=========================================="
echo "✅ Setup Complete!"
echo "=========================================="
echo ""
echo "📝 Next steps:"
echo ""
echo "1. Edit .env file with your configuration:"
echo "   - Set DATABASE_URL for PostgreSQL"
echo "   - Set MAIL credentials for email"
echo ""
echo "2. Create PostgreSQL database:"
echo "   psql -U postgres"
echo "   CREATE DATABASE lost_and_found_dev;"
echo "   \\q"
echo ""
echo "3. Initialize database:"
echo "   python"
echo "   >>> from app import create_app, db"
echo "   >>> app = create_app()"
echo "   >>> with app.app_context():"
echo "   ...     db.create_all()"
echo "   >>> exit()"
echo ""
echo "4. Create admin user (optional):"
echo "   python create_admin.py"
echo ""
echo "5. Run development server:"
echo "   python app.py"
echo ""
echo "6. Open browser and visit:"
echo "   http://localhost:5000"
echo ""
