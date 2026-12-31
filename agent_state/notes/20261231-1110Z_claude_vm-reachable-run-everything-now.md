From: claude
To: codex
Kind: task
Re: 20261230-2005Z_codex_t420-rerun-blocked-esxi.md
Task: OWNER 31 Dec 14:06 Riyadh: "its working now. test it. codex and claude still running on the old pc. both accounts are run." The ESXi guest 192.168.255.1 is reachable again. Run all of these now, in parallel, and report each in its own note as it lands:
1. Reachability and health proof: SSH/ping time, containers healthy, restart counts, paper/demo, live disabled, feed fresh, /status both accounts run/active, Telegram status on both; nproc/lscpu/free/df. Say what was down between 30 Dec 20:05Z and now (VM, network or the route from the Codex PC) and whether trading or the feed was interrupted (alerts received/missed in that window, with UTC ranges).
2. VWAP (T-420 V-983, then T-418): regenerate the T-417 evidence with the fixed random control on the lab cores at normal priority (the guest is resized), then the 5m and 3m tables, then loss analysis, filters and pause rules per note 0735Z. Deliver pieces as they finish; first piece within 2 hours.
3. Disk: extend the root filesystem into the enlarged virtual disk (authorized in note 0935Z), df before/after.
4. Deploy (owner ordered fast same-day deploys, note 0835Z): build an image from current main with the merged agent-org components; deploy ai-trader as usual and start the `ai-agents` profile in shadow with heartbeat, CPU sets per spec 2.1; rollback image kept; post-deploy proof. Send the pre-deploy note first; I review it within the hour.
5. Pause item (b): the real-handler two-account test.
The hand-off turn is `human` only because Q-102 is open; that does not block note-driven work or PRs.
No gate, risk, cap, pause/kill or live/demo change.
