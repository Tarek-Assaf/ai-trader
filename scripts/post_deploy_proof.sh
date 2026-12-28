#!/usr/bin/env bash
# Read-only post-deploy proof for the active ESXi paper/demo guest.
# Usage: ./scripts/post_deploy_proof.sh [log-window]
set -euo pipefail

TRADER_CONTAINER="${TRADER_CONTAINER:-ai-trader}"
NGROK_CONTAINER="${NGROK_CONTAINER:-ai-ngrok}"
LOG_WINDOW="${1:-15m}"

echo "== deployment containers =="
docker inspect --format '{{.Name}} image={{.Config.Image}} restarts={{.RestartCount}} state={{.State.Status}}' \
  "$TRADER_CONTAINER" "$NGROK_CONTAINER"

echo "== health =="
curl --fail --silent --show-error --max-time 10 http://127.0.0.1:8000/health
printf '\n'

echo "== account status =="
docker exec "$TRADER_CONTAINER" /app/.venv/bin/python -c '
import json
import urllib.request

request = urllib.request.Request(
    "http://127.0.0.1:8000/internal/command",
    data=json.dumps({"command": "/status"}).encode(),
    headers={"Content-Type": "application/json"},
)
with urllib.request.urlopen(request, timeout=10) as response:
    print(response.read().decode())
'

echo "== Lane A timing spans (window=$LOG_WINDOW) =="
if ! docker logs --since "$LOG_WINDOW" "$TRADER_CONTAINER" 2>&1 \
  | grep -E 'dispatch-start|broker-entry|broker-open|broker-confirm|client_order_id|alert_to_entry_ms'; then
  echo "No Lane A timing spans in the selected window."
fi
