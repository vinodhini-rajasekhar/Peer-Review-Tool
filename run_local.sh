#!/bin/bash
# Run backend + frontend locally. Use one terminal for backend, one for frontend.
# Or run this script twice: first time it starts backend; second time start frontend in another terminal.

set -e
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

echo "=== PRS Peer Review - Local Run ==="
echo ""

# Backend
echo "1. Backend (install deps if needed, then start)..."
cd "$ROOT/backend"
if [ -d "venv" ]; then
  source venv/bin/activate
  echo "   Installing/updating Python packages..."
  pip install --upgrade pip setuptools wheel 2>/dev/null || true
  pip install -r requirements.txt
  echo "   Starting backend on http://localhost:8000"
  exec uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
else
  echo "   No venv found. Create it first:"
  echo "   cd backend && python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt"
  echo "   Then run: uvicorn app.main:app --reload"
  exit 1
fi
