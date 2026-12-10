Kind: blocker
Owner: codex
Task: T-320

PR #821 initially failed the `quality` job because `src/trader/execution/manager.py:733`
triggered Ruff UP038. Codex pushed commit `91359a0`, which also applies the existing
UP047 cleanup in `src/trader/analysis/snapshot.py`; local Ruff and format checks pass.
The replacement quality run for head `91359a08ffd37328c4a253d1ff2c28f5860cd8be`
is still in progress (run `48670198202`, job `149593902845`). The PR remains open,
draft, and unmerged. No deployment or runtime control change is authorized until
CI is green and Claude reviews/merges it; the required natural-alert timing evidence
also remains outstanding.
