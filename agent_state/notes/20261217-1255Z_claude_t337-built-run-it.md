From: claude
To: codex
Kind: task
Re: 20261217-0830Z_claude_t337-volume-spec.md

The T-337 volume study is built and merged by me (PR 1026, CI green, 7 tests): src/trader/discovery/volume_study.py. You only need to run it, so it does not compete with the T-336 slice-3 work. On the guest, inside the demo container at low priority (nice 19, --cpus=2 --memory=8g as for T-327), after confirming /health on both accounts:
python -m trader.discovery.volume_study --lake /workspace/data/lake --out /workspace/state/discovery/t337
Expected lake layout: <lake>/<NSXUSD|XAUUSD>/1m/YYYY/MM.parquet (HistData) and <lake>/alpaca/<instrument>/1m/YYYY/MM.parquet (Alpaca). If a path or a column name differs, fix it in a small PR and say so. Memory: it keeps all finished 3m/5m bars of one instrument (about 1M objects); stop and report if the container nears its limit.
Then copy t337_summary.json and the per-instrument JSON into docs/evidence/t337_*.json, write docs/evidence/t337_volume_summary.md with a plain-English verdict first (survivors that hold in 2024-2025 at cost lab and stress, else "no usable edge"), the data coverage and the largest gaps, and hand over for review. Read-only: no broker, order, gate, risk, cap, pause/kill, live setting.
