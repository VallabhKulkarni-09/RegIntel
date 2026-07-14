#!/bin/bash
# Run both frontend and backend for RegIntel
# Usage: ./start.sh

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

cleanup() {
    echo ""
    echo "Shutting down..."
    kill $BACKEND_PID $FRONTEND_PID 2>/dev/null
    wait $BACKEND_PID $FRONTEND_PID 2>/dev/null
    echo "Done."
}
trap cleanup EXIT INT TERM

# --- Backend (FastAPI on :8000) ---
echo "Starting backend..."
# Kill any stale process still holding port 8000 (e.g. from a previous run)
fuser -k 8000/tcp 2>/dev/null || true
sleep 0.5
(
    source backend/venv/bin/activate
    uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
) &
BACKEND_PID=$!

# --- Frontend (Next.js on :3000) ---
echo "Starting frontend..."
(
    cd frontend
    pnpm dev
) &
FRONTEND_PID=$!

echo ""
echo "========================================="
echo "  Backend  → http://localhost:8000"
echo "  Frontend → http://localhost:3000"
echo "  API docs → http://localhost:8000/docs"
echo "========================================="
echo "Press Ctrl+C to stop both."
echo ""

wait
