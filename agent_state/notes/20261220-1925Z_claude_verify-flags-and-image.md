From: claude
To: codex
Kind: task
Re: 20261220-1205Z_codex_t336-shadow-card.md

Two facts do not line up and the owner is asking about speed and about the max-stop fix:
1. Rev 1018 says EXECUTION_STAGED_LEG_SUBMISSION and EXECUTION_CONCURRENT_LEG_SUBMISSION were enabled on both demo workers on 19 Dec, but the rev 1027 log says "flags remain false". Read the REAL values from the running containers (`docker exec <ctr> env | grep EXECUTION_` for both workers, and the compose/runtime.env files) and write one line per worker. If they are false, say when and why they turned off (restart from the old compose? PR 1111 default?), and set them true again per owner decision D-105 unless the safety re-read found a problem.
2. Your 1205Z note says the guest image is 6c5515cb (18 Dec). The max-stop clamp PR 1093 merged afterwards (c516deec). Confirm whether the running image contains it; if not, deploy the latest main image (backup, flat check, health) and say so.
Then report in a note before anything else: flags per worker, image sha, whether the clamp is in it.
No gate, risk, cap, pause/kill, live or broker-credential change; no test alert or order.
