#!/bin/bash
# Start the Solar Monitoring Frontend Dashboard

cd /home/pi/Desktop/solar/frontend

echo "Starting Solar Monitoring System Frontend..."
echo "Dashboard will be available at http://localhost:3000"
echo "Press Ctrl+C to stop"
echo ""

# Check if node_modules exists
if [ ! -d "node_modules" ]; then
    echo "Installing dependencies (first run)..."
    npm install
fi

echo "Starting React development server..."
npm start
