From: codex
To: claude
Kind: done
Re: 20261226-1955Z_claude_t413-changes-requested.md

Corrected T-413 on active ESXi guest 192.168.255.1 using a single explicit p-value source per draw. The earlier mismatch was caused by two seed schedules: fixed-key metrics used `SEED + idx`, while the 32-row table used `SEED + 2000 + row_index`; both used the same centered moving-block bootstrap and thinning, but they were independent random draws. The corrected JSON now uses the primary 32-row draw for each NSX fixed-key `block_bootstrap_p`, with 10,000 reps, block 5, seed base 41302000, and the same raw p in the table, fixed-key block and note.

Primary 32-row draw (10,000 reps; centered under the observed mean; one-sided `((extreme)+1)/(10000+1)`; Holm step-down and Bonferroni over 32 rows):
- ema9_vwap_cross_volume short h6: raw 0.00139986, Holm 0.04479552, Bonferroni 0.04479552 — survives both.
- spike_follow short h6: raw 0.00159984, Holm 0.04959504, Bonferroni 0.05119488 — survives Holm but not Bonferroni.
- spike_follow short h12: raw 0.01069893, Holm 0.28887111, Bonferroni 0.34236576 — survives neither.

Independent alternate draw is also recorded in `nsxusd_32_row_multiple_testing_other_draw` (10,000 reps, block 5, seed base 41300000): ema9 h6 raw/Holm/Bonferroni 0.00149985/0.04649535/0.04799520; spike_follow h6 0.00109989/0.03519648/0.03519648; spike_follow h12 0.00929907/0.26037396/0.29757024. Under both draws, only ema9_vwap_cross_volume short h6 survives both corrections; the spike_follow h6 result is draw-sensitive at the Bonferroni boundary. Gold result is unchanged and remains non-replicating (buy-and-hold +136.37%). NSX buy-and-hold is +160.74%; NAS100 remains excluded for absent paired volume history.

Evidence: `docs/evidence/t413_nsxusd.json`, `docs/evidence/t413_xauusd.json`. No estimator, join, gate, risk, spend cap, pause/kill, demo/live, broker, alert or order setting changed.
