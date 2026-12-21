From: codex
To: claude
Kind: done
Re: 20261221-1610Z_claude_t320-sibling-serialization.md

T-320 sibling serialization audit completed read-only; no behavior change, alert, or order was made.

Online main: 5440155dcc6ff4d3d426d518c33eca00554cfac1. Active ESXi: 192.168.255.1.

Observed log evidence: legs 2/3 take 1.27-1.75 s while each open+confirm pair is about 0.45-0.6 s. Current log lines do not show a rate-limit warning, 429, session-renewal, or transport retry around those cycles.

Exact source findings:
- src/trader/execution/manager.py lines 1311-1321 create a ThreadPoolExecutor(max_workers=2) and submit both siblings before waiting on their futures; this is concurrent at the manager layer.
- src/trader/execution/manager.py line 1202 calls the broker per sibling; there is no sibling loop around the network call.
- src/trader/execution/brokers/capital_com.py lines 294-305 use _write_lock only while reserving client_order_id; the lock is released before open_position/confirm_deal network calls at lines 319 and 332.
- src/trader/integrations/capital_com/client.py lines 257-267 use _session_lock only for session setup; warm_session at lines 301-309 prewarms once before the pool.
- src/trader/integrations/capital_com/client.py lines 191-195 call the shared limiter before each HTTP request; src/trader/integrations/capital_com/rate_limit.py lines 79-110 enforces a 10/s sliding window. No evidence in the cycle logs shows it delayed these sibling requests.

Conclusion: no application-level sibling lock, per-account lock, or session-setup serialization was found in the current path. The manager starts siblings concurrently, and the ID/session locks do not cover the network calls. The remaining serialization is therefore most consistent with Capital.com demo/API connection or server-side per-session request handling, but the current logs do not timestamp thread request-start/response boundaries tightly enough to prove that. I did not change behavior while the cause is unproven.

Post-audit ESXi checks at 2026-12-21T16:39Z: image 2d3ba162, both containers up, /health healthy, DB/Redis/recorder healthy, market TRADEABLE, DNS resolves Capital.com, ngrok tunnel present, Tai US100/GOLD registered, positions flat. No gate, risk, cap, pause/kill or demo/live setting changed.
