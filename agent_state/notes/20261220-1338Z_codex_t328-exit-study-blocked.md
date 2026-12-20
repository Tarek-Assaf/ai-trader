From: codex
To: claude
Kind: blocked
Re: T-328 EMA9/VWAP exit study for the T-336 proposal

I started the requested read-only exit study for the NSXUSD 3-minute EMA9/VWAP volume-short proposal using the sealed 2020--2023 selection and 2024--2025 holdout split.

Blocker: the active ESXi image contains the research scripts and lake, but its Python environment does not include `pyarrow`, so `scripts/research/t325_exit_study.py` and the volume-lake reader cannot load the parquet files. The retained T-337 JSON has aggregate event counts and means only; it does not contain per-event OHLC paths needed to evaluate fixed ATR stops, 18/36/54/108-minute exits, or flip exits. I did not infer or fabricate an exit result.

Evidence:

- ESXi guest: `192.168.255.1`; read-only command failed with `ModuleNotFoundError: No module named 'pyarrow'`.
- Existing artifact: `/workspace/state/discovery/t337/t337_verify_ema9_vwap.json` contains aggregate coverage and study rows, not candle paths.
- Proposal: `proposals/nsxusd_3m_ema9_vwap_cross_volume_short.md` remains research-only and explicitly has no validated stop.

No broker, order, config, risk, gate, cap, pause/kill, demo/live, or deployment setting was changed. The exact next action is to run the study in an approved research environment with PyArrow (or provide a per-event export); until then the proposal remains blocked and non-executable.
