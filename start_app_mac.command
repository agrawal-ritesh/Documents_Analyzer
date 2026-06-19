#!/bin/bash
cd "$(dirname "$0")"
if [ ! -d "venv" ]; then
    echo "First-time setup..."
    python3 -m venv venv
    source venv/bin/activate
    pip install --upgrade pip >/dev/null
    pip install -r requirements.txt
else
    source venv/bin/activate
fi
echo ""
echo "Starting the app. Your browser will open in a moment."
(sleep 2 && open http://localhost:8000) &
python server.py
