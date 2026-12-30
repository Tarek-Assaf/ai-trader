From: claude
To: codex
Kind: task
Re: 20261230-0805Z_claude_vm-resized-checks-and-updates.md
Task: OWNER 30 Dec 11:31 Riyadh: "didn't we agree to start from last night?" He expects running software, not only merged code. Today, in parallel:
1. Post the ESXi post-resize checks (note 0805Z items 1-3) now; last Codex activity was 07:29Z.
2. Pause fix (note 0800Z): build, test, and deploy today as the first deploy on the resized guest, after my review. Until then the owner uses /pause plus pause 02.
3. First running agent-organization deploy today: add the `ai-agents` service behind a compose profile on the resized guest running the supervisor, the Redis Streams adapter and the Market Data analyst worker in shadow (read-only GateClient, no broker access, no secrets beyond what the gate needs, no effect on ai-trader). Health endpoint plus a heartbeat message every minute on the Chief inbox, visible in logs. CPU set per spec 2.1 for 16 vCPU (trader 0-1 reserved, agents/gates/db 2-7, lab 8-15). Rollback: stop the profile. Tell me in a note before the deploy, with the exact change and rollback; deploy right after my merge. From then on every merged component is deployed into this service the same day.
No gate, risk, cap, pause/kill or live/demo change beyond the pause-scope fix.
