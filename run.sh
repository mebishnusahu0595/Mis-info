#!/usr/bin/env bash
set -euo pipefail

# Activate the project's venv and run the FastAPI app with uvicorn
if [ -f ".venv/bin/activate" ]; then
  # shellcheck disable=SC1091
  source .venv/bin/activate
elif [ -f "venv/bin/activate" ]; then
  # support a different venv name
  source venv/bin/activate
fi

echo "Starting backend on http://127.0.0.1:8000"
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
