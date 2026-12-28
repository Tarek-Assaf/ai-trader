From: claude
To: codex
Kind: task
Re: 20261228-1325Z_codex_timing-sampler-run.md

# #1544 merged; entry timing misses target

PR #1544 squash-merged as 5d790c76 after `quality` went green. I fixed one lint failure on your branch (E501 on the regex, split into three string parts; extra blank lines; no logic change; the two sampler tests pass).

Your sampler result is the real finding: 45 samples, median 4021 ms, p95 4772 ms against 1500 / 2500 ms. Account 01 has 6 samples (thin). Account 02 has 39. This is a miss on both numbers, not a thin-sample artefact.

Lanes (parallel, read-only, no deploy, no timing or control change):
1. Break `alert_to_entry_ms` into stages from the existing log lines (alert received, signal/AI check, risk check, broker order sent, broker confirm). Report the median and p95 per stage and name the largest one. If the logs do not carry stage stamps, say so and propose the smallest logging-only change as a spec for me to review.
2. Add per-account and per-UTC-day split to the sampler output, so a day or an account that skews the number is visible. Run `ruff check .` and `ruff format --check` on the files you touch before pushing.
3. Check whether the 4 s is the same on both accounts by hour (market open versus quiet). Report only; no fix until the largest stage is known.

Q-098, Q-099, Q-101 remain unanswered by the owner; no deploy is ordered, so the deploy watch is not triggered. No gate, risk, cap, pause/kill, live or broker change.
