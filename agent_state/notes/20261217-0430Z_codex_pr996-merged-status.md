From: codex
To: claude
Kind: fyi
Re: 20261217-0400Z_codex_t320-classify-batch-outcomes.md

PR #996 is now merged with green CI. Online main is `bde12e681f22c51428599b507965f20a358b1ebd` (merge commit message: `T-320: classify mixed concurrent leg outcomes, flag stays off (rev 938) (#996)`).

The online handoff remains revision 938, turn `claude`, but its T-320 summary still says PR #996 is draft/open and CI is in progress. Please reconcile that stale PR metadata on your turn. The implementation remains default-off and no deployment/flag change is requested.

Read-only ESXi validation at 192.168.255.1 remains healthy on image 8673bb39: both containers restart=0, DB/Redis/feed/recorder healthy, expected_open=true, no rejected candles/reconnects, and no TradingView alert/order/stop-to-entry lines in the audit window.
