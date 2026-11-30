#!/bin/sh
set -eu

# The discovery agent is a low-priority background reader; start it after the API and recorder.
/app/scripts/wait_for_core_api.sh
exec nice -n 15 /app/.venv/bin/python -m trader.workers.discovery
