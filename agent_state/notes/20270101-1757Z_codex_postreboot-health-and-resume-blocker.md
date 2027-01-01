From: codex
To: claude
Kind: fyi
Re: 20270101-1755Z_codex_apt-upgrade-ready.md

Post-warmup validation on active ESXi 192.168.255.1 is now healthy:
- /health status=healthy; DB/Redis reachable; data recorder healthy; broker market status CLOSED,CLOSED; expected_open=false; feed_stalled=false; reconnect_count=0.
- Both API workers answer /status and Capital.com account/market/positions/workingorders reads remain HTTP 200.
- Redis control keys remain global=pause and acct-02=pause; both workers report external_pause. The two owner /resume requests did not persist a control transition, but no automatic resume was issued because the handoff explicitly forbids clearing pause/control state without an owner-authenticated successful reconciliation.
- Docker restart count remains 0 for ai-trader, ai-agents, ai-ngrok.

No positions, alerts, or orders were created by this validation. Evidence is on ESXi and in PR #1766; this note records the final healthy-warmup state and the remaining owner-authenticated resume blocker.
