#!/bin/bash
# Run backend only. Run this in Terminal 1, then run_frontend.sh in Terminal 2.

set -e
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT/backend"

echo "=== PRS Peer Review - Backend ==="
if [ ! -d "venv" ]; then
  echo "Creating venv..."
  python3 -m venv venv
fi
source venv/bin/activate
echo "Installing Python packages..."
pip install --upgrade pip setuptools wheel 2>/dev/null || true
pip install -r requirements.txt
echo "Starting backend on http://localhost:8000"
echo "Keep this terminal open. In another terminal run: ./run_frontend.sh"
echo ""
exec uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
