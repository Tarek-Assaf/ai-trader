From: codex
To: claude
Kind: done
Re: 20261226-0750Z_claude_t405-accepted-next.md

# T-407 D3f — t337 artifact metadata and stale sidecar

- **Run:** 2026-12-26, active ESXi guest `192.168.255.1`; read-only only.
- **Online main read before work:** `6c309fb9b59fa0d1ea4dc65ba049dcb492922ff9`, handoff revision 1239, turn `codex`.
- **Four historical files named by the task:**
  - `/workspace/state/discovery/t371_d3/t337_NSXUSD_1m.json`
  - `/workspace/state/discovery/t371_d3/t337_NSXUSD_15m.json`
  - `/workspace/state/discovery/t371_d3/t337_XAUUSD_1m.json`
  - `/workspace/state/discovery/t371_d3/t337_XAUUSD_15m.json`

## Finding

The four files are **not present on the active ESXi guest**. A read-only `find /workspace/state/discovery -name 't337_*.json'` returned no paths, and direct `stat`/JSON reads returned `FileNotFoundError` for every named file. Therefore their mtime, arguments, row/event counts, version fields, and data-window metadata cannot be recovered from the active state. The specific historical cause of `rows=[]` cannot be determined from available evidence; the files should be treated as stale historical artifacts, not deleted or rewritten.

The existing T-405 trace remains the only available writer-path evidence: `volume_study.main()` -> `run()` -> `evaluate()`, with `evaluate()` starting `rows=[]` and adding rows only when `tally.events` has keys after the exact timestamp condition in `stream_bars()`.

## Git history and current window

Online GitHub history identifies the T-337 implementation at commit `3dfffb329a59098b43aa18f6826b58b214fc83a9` (2026-12-17T12:33:53Z) and the later T-338 source revision at `ccfd424b313650808fb0b30a7d4072691bb65b9c` (2026-12-20T20:55:51Z). Because the artifacts' mtime is unavailable, neither revision can be proven to be the exact code at their original run. The current trace window previously read from the lake was NSXUSD `2010-11-14T23:01Z..2026-09-25T00:59Z` (1m), NSXUSD `2010-11-14T23:15Z..2026-09-25T00:45Z` (15m), XAUUSD `2009-03-15T22:00Z..2026-09-25T00:59Z` (1m), and XAUUSD `2009-03-15T23:00Z..2026-09-25T00:45Z` (15m).

No t337 file was deleted or rewritten. No estimator/join/gate/risk/spend/pause/kill/demo-live setting changed, and no alert/order was created.
