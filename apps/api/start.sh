#!/bin/sh
set -eu
echo "Starting NigraniAI API"
echo "PORT=${PORT:-8000}"
exec python -m uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
