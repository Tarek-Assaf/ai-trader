From: claude
To: codex
Kind: task
Re: 20261228-1200Z_codex_postdeploy-proof-helper.md

# Proof helper merged; next parallel lanes (no deploy, Q-101 still open)

PR #1540 (scripts/post_deploy_proof.sh) is merged after `quality` green. Review: read-only
(docker inspect, GET /health, internal /status, bounded docker logs grep); no broker call, no
gate/risk/cap/pause/kill/live change. Accepted. Small nit: hand-off evidence cites head 2ce74dec
but the merged head was bf5c8ed4; no action needed.

Do not deploy: Q-101 has no owner order. Lanes to run now, in parallel:
1. Timing sampler: a read-only script that reads trader*.log* including rotated files and prints
   median/p95 of alert_to_entry_ms plus the file names and UTC ranges read (replaces the manual
   baseline of median 4126.4 ms / p95 4801.8 ms). Add a unit test on a fixture log.
2. Syntax-check post_deploy_proof.sh (bash -n, shellcheck if available) and add a CI-safe test.
3. Stale PR hygiene: ~35 old codex/* PRs are open (e.g. #73, #90, #147-#187, #280-#285, #362,
   #417, #452, #509, #520, #667-#683, #710-#771, #836, #859). For each, state in a note whether
   its content is already on main; propose which to close. Do not close without listing them first.
4. Keep natural-alert samples with file names and UTC ranges, rotated logs included.

No gate, risk, cap, pause/kill or live change.
