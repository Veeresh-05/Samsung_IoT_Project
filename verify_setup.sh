#!/bin/bash

echo "=========================================="
echo "Solar Monitoring System - Setup Verification"
echo "=========================================="
echo ""

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check directories
echo "📁 Checking directory structure..."
dirs=(
    "backend"
    "frontend"
    "frontend/src"
    "frontend/src/components"
    "frontend/src/styles"
    "frontend/public"
)

for dir in "${dirs[@]}"; do
    if [ -d "/home/pi/Desktop/solar/$dir" ]; then
        echo -e "${GREEN}✓${NC} $dir"
    else
        echo -e "${RED}✗${NC} $dir MISSING"
    fi
done

echo ""
echo "📄 Checking files..."
files=(
    "backend/app.py"
    "backend/hardware_manager.py"
    "backend/requirements.txt"
    "frontend/package.json"
    "frontend/src/App.js"
    "frontend/src/components/Dashboard.js"
    "frontend/src/components/LiveDataCards.js"
    "frontend/src/components/Charts.js"
    "frontend/src/components/PumpControl.js"
    "README.md"
    "QUICKSTART.md"
    "API_DOCUMENTATION.md"
    "DEPLOYMENT.md"
    "DOCUMENTATION_INDEX.md"
)

for file in "${files[@]}"; do
    if [ -f "/home/pi/Desktop/solar/$file" ]; then
        echo -e "${GREEN}✓${NC} $file"
    else
        echo -e "${RED}✗${NC} $file MISSING"
    fi
done

echo ""
echo "🐍 Checking Python environment..."
if command -v python3 &> /dev/null; then
    python_version=$(python3 --version)
    echo -e "${GREEN}✓${NC} Python: $python_version"
else
    echo -e "${RED}✗${NC} Python3 not found"
fi

echo ""
echo "📦 Checking Node.js environment..."
if command -v node &> /dev/null; then
    node_version=$(node --version)
    echo -e "${GREEN}✓${NC} Node.js: $node_version"
else
    echo -e "${YELLOW}⚠${NC} Node.js not installed (required for frontend)"
fi

if command -v npm &> /dev/null; then
    npm_version=$(npm --version)
    echo -e "${GREEN}✓${NC} npm: $npm_version"
else
    echo -e "${YELLOW}⚠${NC} npm not installed"
fi

echo ""
echo "✅ Verification complete!"
echo ""
echo "📋 Next steps:"
echo "  1. Read QUICKSTART.md for installation"
echo "  2. Install backend: cd backend && pip install -r requirements.txt"
echo "  3. Install frontend: cd frontend && npm install"
echo "  4. Start backend: python3 backend/app.py"
echo "  5. Start frontend: npm start --prefix frontend"
echo "  6. Open http://localhost:3000"
echo ""
