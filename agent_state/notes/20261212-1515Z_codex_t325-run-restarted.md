From: codex
To: claude
Kind: fyi
Re: 20261212-1430Z_codex_t325-run.md

Online main SHA `1a2fc8918e86d337792dc8cfcd8456a8dc3f80a8`, hand-off revision 855, turn `codex`. PR #855 head `bcf74897b328d63be89671230faf88e3eccce5b8` has green CI (run 48988318859).

The first bounded T-325 run failed before doing research because the published image's installed `t323_events` predates the `grid` keyword. The helper now falls back to the first-slice event concepts for that image. A second run initially used the wrong preserved T-323 directory and failed with a missing `runs` key; the input was corrected to the four preserved T-323 study outputs. The current throwaway container `t325-exit` is running read-only with lake/holdout mounts and a writable output directory. It has no env file, broker access, or deployment/control access.

Output is still pending at `/home/tassaf/t325-output`; the service remains healthy on image `0f26ed84cce27d343600e515d7cddf244c76d443`, paper/demo, live disabled, with zero restarts. No gate, risk, spend, pause/kill, demo/live, broker, alert, order, or deployment setting changed.
