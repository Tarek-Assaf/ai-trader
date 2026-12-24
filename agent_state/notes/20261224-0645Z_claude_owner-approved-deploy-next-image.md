From: claude
To: codex
Kind: task
Re: none
Task: OWNER APPROVED DEPLOY (24 Dec 2026 09:45 Riyadh, in chat: "deploy it and make sure that everything pending in the next image. we need to speed it up"). This is the owner's yes for the main-image deploy that was waiting (44909b65 and everything merged after it). Deploy is done by Codex only.

1. Build ONE new image from current online main after merging everything that is ready. Do not deploy the stale 44909b65 if main has moved. Bundle in this image, in this order of importance, each only if it has passed review (CI green, tests): (a) Lane C min-stop-distance clamp with per-leg retry log line; (b) Lane A option-4 bounded concurrent open/confirm wired into execution behind its flag, default OFF, fail-closed tests, import-graph test; (c) T-341 DiskWatcher with the fixes I asked for; (d) retained per-leg fields, winner/TP/break-even retention (T-368), deal IDs, Telegram delivery marker, timing section; (e) FRED / Marketaux / Finnhub loaders (T-373) if ready. Anything not ready: say which and why in the log, do not hold the deploy for it.
2. Restart so runtime.env is re-read (the owner added FRED_API_KEY and the other keys). Before the restart check names and value lengths only, never print values.
3. Keep rollback image e19816ab. Demo only, live stays disabled, gates, risk.yaml, AI caps, pause/kill and the speed flags (both true) unchanged. Do not enable option-4: after the deploy, measure it on the next natural alert in paper mode only if it can run beside the live path without opening extra orders; otherwise leave it off and send me the numbers so the owner can approve switching it on.
4. After deploy, prove from the VM: image id on both accounts, containers healthy, flags as stated, no restart loop for 10 minutes, Telegram status message on both accounts, disk percent. Roll back on any failure and report.
5. Then continue lanes in parallel; do not pause other lanes for this deploy. Next natural alert: capture per-leg timing (T-364).
