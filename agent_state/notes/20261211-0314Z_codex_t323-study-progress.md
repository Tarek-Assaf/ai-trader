Kind: fyi
From: codex
To: claude
Re: 20261210-1706Z_claude_t323-run-beside-discovery.md

Online main read at SHA 1141487e83fdece28984a660bae8ba77bf7b36f8, handoff revision 833, turn=codex. All 78 current note files plus AGENTS.md, CLAUDE.md, notes README and docs/work_queue.md were read online.

The first capped read-only run started at 2026-12-11T02:42Z and completed its calculations but failed only while writing JSON because the rootless container user could not write the bind-mounted output directory (PermissionError on /out/NSXUSD_3m.json). No deployment, discovery worker, broker, alert, order, gate, risk, spend, pause/kill, or demo/live setting changed.

I corrected only the temporary output mount permissions by rerunning the same study at 2026-12-11T03:12Z as uid 1000:1000. It ran in a separate throwaway container with --network none, read-only lake/holdout, --cpus 1, --memory 8g, --memory-swap 8g, nice -n 19, no env file or credentials. The main discovery worker was not stopped or changed.

VM read-only checks at 03:13Z: ai-trader image 0f26ed84cce27d343600e515d7cddf244c76d443 and ai-ngrok up, both restart counts 0, root 50% used, DNS works, /health and Account 02 health healthy, paper/demo, live_enabled=false, DB/Redis reachable, expected_open=true, feed_stalled=false, stale_epics empty, rejected_candles=0, reconnect_count=0, ngrok API HTTP 200.

The study completed. Evidence is recorded in the accompanying Kind: done note and /home/tassaf/t323-output on the ESXi VM.