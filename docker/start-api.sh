#!/bin/bash
# Starts the three games and then the gateway, all on 127.0.0.1 (the same ports as start_dev.cmd).
# If JWT_SECRET or INTERNAL_SECRET is empty, a fresh random one is made for this run, so no secret is stored in the image.
set -e

new_secret() { python -c "import secrets; print(secrets.token_urlsafe(48))"; }
[ -n "$JWT_SECRET" ] || JWT_SECRET=$(new_secret)
[ -n "$INTERNAL_SECRET" ] || INTERNAL_SECRET=$(new_secret)
export JWT_SECRET INTERNAL_SECRET

run() {  # run <service> <port>
  svc="$1"; port="$2"
  ( cd "/app/$svc" && SERVICE_NAME="$svc" PYTHONPATH=/app/shared:/app/harness \
      exec "/opt/venv/$svc/bin/python" -m uvicorn main:app --host 127.0.0.1 --port "$port" ) &
}

run mystery 8301
run kitchen 8302
run quiz 8303
run gateway 8300

# If any service stops, stop the container so Docker can show the problem.
wait -n
echo "A service stopped. Stopping the container." >&2
kill 0
exit 1
