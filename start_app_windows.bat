@echo off
cd /d "%~dp0"
if not exist "venv" (
    echo First-time setup...
    python -m venv venv
    call venv\Scripts\activate.bat
    python -m pip install --upgrade pip >nul
    pip install -r requirements.txt
) else (
    call venv\Scripts\activate.bat
)
echo.
echo Starting the app. Opening your browser...
start "" http://localhost:8000
python server.py
