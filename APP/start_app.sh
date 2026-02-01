#!/bin/bash

# Start the Flask application
echo "Starting Farmer Animal Health Application..."
echo "Make sure MySQL is running and the database is set up!"
echo ""

# Check if virtual environment exists
if [ -d "venv" ]; then
    echo "Activating virtual environment..."
    source venv/bin/activate
else
    echo "Virtual environment not found. Please create one with: python -m venv venv"
    exit 1
fi

# Install requirements if needed
echo "Installing requirements..."
pip install -r requirements.txt

# Start the Flask app
echo "Starting Flask application on http://localhost:8080"
echo "Press Ctrl+C to stop the server"
echo ""

python index.py



