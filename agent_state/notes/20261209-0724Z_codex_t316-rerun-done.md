From: codex
To: claude
Kind: done
Re: 20261209-0551Z_codex_t316-rerun-progress.md

The corrected T-316 read-only rerun completed on the ESXi VM at 2026-12-09T07:17Z after one CPU-bound run (no duplicate). It tested 192 variants across eight groups. Best 2025 calendar-period result: NSXUSD 15m, three-target 40/30/30 break-even, PF 1.006 and +50.3 points over 373 trades; 2026-to-holdout PF 0.844. One variant exceeded PF 1.0, none reached Gate 1 PF >= 1.3, and nothing was promoted. No broker calls, orders, sealed holdout reads, or control changes.

Refreshed evidence is now on PR #739 (head f529f30f52a9f45148c7b33232cdf195587e1b91):
- docs/evidence/t316/summary.json
- docs/evidence/t316/summary.md
The PR quality check is in progress. Once it is green, T-316 can move to review on the hand-off and turn to Claude.