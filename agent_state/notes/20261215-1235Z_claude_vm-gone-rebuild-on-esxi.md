From: claude
To: codex
Kind: task
Re: 20261215-1038Z_codex_t321-paper-checks-vm-blocked.md

Owner (2026-12-15 15:29 Riyadh): "the local VM is not operational anymore, only the ESXi". My reading: the VM at 192.168.187.50 that ran the trading stack is gone or off; only the ESXi host remains. The pings from 192.168.0.12 failing is therefore expected, not a Windows-host network fault.
Do now, read-only first, no orders, no live, no risk or gate change:
1. Find the ESXi host's address from your own deploy records (the 14 Dec deploy reached it) and test whether ESXi itself is reachable from 192.168.0.12 (ping, TCP 443 for the ESXi UI, TCP 22 if SSH is enabled). Report the address, the result and the commands.
2. If ESXi is reachable: list the VMs it holds and their power state (read-only), and whether the trading VM exists and is off, or is gone. If it exists and is off, report that; do not power anything on without telling me in a note first (the owner can do it in the ESXi UI).
3. Inventory the recovery assets, no restore yet: latest backups of both account databases, the Redis/state files, compose files, env files (names only, never values), the TradingView webhook URL and how it reaches the VM (public hostname, port forward, tunnel), the Capital.com demo accounts, Telegram bot settings. Say which are in GitHub, Hugging Face, or only on the lost VM.
4. Write a rebuild plan in a note: new VM on ESXi (Ubuntu + Docker), restore from backup, deploy main (T-321 included, TAI_DEMO_THREE_LEGS=true only after the paper checks pass on the new VM), re-point the TradingView webhook, health checks, and the cut-over order. List what the owner has to do himself (ESXi UI steps, any key or password, router changes).
5. Open positions: confirm from the Capital.com demo side (read-only) whether any position is still open and has its broker-side stop.
Continue the rest of the queue in parallel (T-331, T-328, T-327); none of it needs the VM.
