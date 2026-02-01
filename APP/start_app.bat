@echo off
echo Starting Farmer Animal Health Application...
echo Make sure MySQL is running and the database is set up!
echo.

REM Check if virtual environment exists
if exist "venv\Scripts\activate.bat" (
    echo Activating virtual environment...
    call venv\Scripts\activate.bat
) else (
    echo Virtual environment not found. Please create one with: python -m venv venv
    pause
    exit /b 1
)

REM Install requirements if needed
echo Installing requirements...
pip install -r requirements.txt

REM Start the Flask app
echo Starting Flask application on http://localhost:8080
echo Press Ctrl+C to stop the server
echo.

python index.py
pause



