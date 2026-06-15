#!/bin/bash
# Quick Start Guide for Phishing Simulator

echo "╔════════════════════════════════════════════════════════════════╗"
echo "║     Phishing Simulator - Security Awareness Training          ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Check if dependencies are installed
if [ ! -f "venv/bin/flask" ]; then
    echo "📥 Installing dependencies..."
    pip install -r requirements.txt
fi

# Check if database exists
if [ ! -f "phishing_simulator.db" ]; then
    echo "🗄️  Initializing database..."
    export FLASK_APP=run.py
    export FLASK_ENV=development
    flask init-db
    echo "✅ Database initialized with demo data"
fi

echo ""
echo "╔════════════════════════════════════════════════════════════════╗"
echo "║                    DEMO CREDENTIALS                           ║"
echo "╠════════════════════════════════════════════════════════════════╣"
echo "║ ADMIN                                                          ║"
echo "║   Username: admin                                              ║"
echo "║   Password: admin123                                           ║"
echo "║                                                                ║"
echo "║ TRAINER                                                        ║"
echo "║   Username: trainer                                            ║"
echo "║   Password: trainer123                                         ║"
echo "║                                                                ║"
echo "║ EMPLOYEE                                                       ║"
echo "║   Username: employee1 (employee2-5 also available)             ║"
echo "║   Password: emp123                                             ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""

echo "🚀 Starting Phishing Simulator..."
echo "📌 Application URL: http://localhost:5000"
echo ""

export FLASK_APP=run.py
export FLASK_ENV=development

python run.py
