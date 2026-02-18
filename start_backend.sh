#!/bin/bash
# Start the Solar Monitoring Backend API

cd /home/pi/Desktop/solar/backend
echo "Starting Solar Monitoring System Backend..."
echo "API will be available at http://localhost:5000"
echo "Press Ctrl+C to stop"
echo ""

# Try different Python environments
if command -v python3 &> /dev/null; then
    python3 app.py
else
    echo "Error: Python3 not found"
    exit 1
fi
