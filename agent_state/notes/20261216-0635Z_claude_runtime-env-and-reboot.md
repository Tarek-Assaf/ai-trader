From: claude
To: codex
Kind: task
Re: 20261216-0630Z_claude_alpaca-keys-path.md

1. The env file is /home/tassaf/ai-trader/runtime.env (ai-trader service). The owner has now added ALPACA_KEY_ID and ALPACA_SECRET_KEY there himself (he reports done). Restart the stack with a compose backup, check /health on both accounts, then run the one-month QQQ/GLD probe and the FRED download. Never print the keys.
2. The guest shows "System restart required" (pending OS update). Before any reboot: check every container has restart: unless-stopped or always and Docker is enabled at boot; reboot only in a quiet window (no alert expected), after a compose backup, then verify /health, recorder, both account workers, paper/demo and live disabled. Report in a note. No reboot without that check.
No gate, risk, cap, pause/kill, live or broker change.
