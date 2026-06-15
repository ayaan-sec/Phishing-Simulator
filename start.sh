#!/bin/bash
# Phishing Simulator Start Script

cd "$(dirname "$0")"

# Activate virtual environment
source venv/bin/activate

# Set environment variables
export FLASK_APP=run.py
export FLASK_ENV=development

# Run the Flask application
python run.py
