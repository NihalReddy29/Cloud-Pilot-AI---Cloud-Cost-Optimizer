#!/bin/sh
# Wait for PostgreSQL, optionally run migrations, then exec the main process.
set -eu

WAIT_HOST="${POSTGRES_HOST:-postgres}"
WAIT_PORT="${POSTGRES_PORT:-5432}"
RUN_MIGRATIONS="${RUN_MIGRATIONS:-0}"
MAX_ATTEMPTS="${DB_WAIT_ATTEMPTS:-60}"

echo "Waiting for PostgreSQL at ${WAIT_HOST}:${WAIT_PORT}..."
i=1
while [ "$i" -le "$MAX_ATTEMPTS" ]; do
  if python - <<'PY'
import os
import socket
import sys

host = os.environ.get("POSTGRES_HOST", "postgres")
port = int(os.environ.get("POSTGRES_PORT", "5432"))
try:
    with socket.create_connection((host, port), timeout=2):
        sys.exit(0)
except OSError:
    sys.exit(1)
PY
  then
    echo "PostgreSQL is reachable."
    break
  fi
  echo "  attempt ${i}/${MAX_ATTEMPTS} — not ready yet"
  i=$((i + 1))
  sleep 2
done

if [ "$i" -gt "$MAX_ATTEMPTS" ]; then
  echo "Timed out waiting for PostgreSQL." >&2
  exit 1
fi

if [ "$RUN_MIGRATIONS" = "1" ] || [ "$RUN_MIGRATIONS" = "true" ]; then
  echo "Running Alembic migrations..."
  alembic upgrade head
  echo "Migrations complete."
fi

exec "$@"
