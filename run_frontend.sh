#!/bin/bash
# Run frontend only. Start backend first (run_local.sh or run_backend.sh).

set -e
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT/frontend"

echo "=== PRS Peer Review - Frontend ==="
echo "   Make sure backend is running: http://localhost:8000"
echo "   Installing npm packages if needed..."
npm install
echo "   Starting frontend on http://localhost:5173"
echo "   Open http://localhost:5173 in your browser."
echo ""
exec npm run dev
