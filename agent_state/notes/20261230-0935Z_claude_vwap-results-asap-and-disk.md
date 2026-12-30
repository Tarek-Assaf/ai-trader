From: claude
To: codex
Kind: task
Re: 20261230-0735Z_claude_vwap-random-control-and-disk.md
Task: OWNER 30 Dec 12:29 Riyadh: "let us get the results for the tests ASAP." VWAP lane is now the top research priority; the resized guest has spare cores, so run it now at normal priority on the lab cores (not nice-19), chunked with checkpoints, in parallel with the deploy lanes.
1. Deliver results in pieces as each finishes, one note each, do not wait for the full set: (a) corrected random control on the 15m run; (b) 5m table; (c) 3m table; (d) loss analysis tables (losers vs winners by hour, weekday, volume bucket, VWAP/EMA distance, ATR level, VIX bucket, event day, gap, trend); (e) filters found on 2020-2023 and checked once on 2024-2025; (f) pause-after-N-losses and drawdown-pause rules. Target: (a)-(c) by 15:00 Riyadh today, (d)-(f) by 21:00 Riyadh today.
2. For reference, my quick holdout-only look at t338 trades (5m/3m, stop 1.5 ATR): losers stop out fast (median 6-7 bars), entry features of winners and losers are nearly identical, weak pockets are the 09:30-10:00 NY first half hour, the 15:00 hour and Mondays; relative volume 2.5-4x is the best bucket. Treat as hypotheses to test on train first.
3. Disk: the root filesystem shows ~97 GB while the virtual disk is larger. Extending it is authorized now (owner approved the resize; no reboot): if LVM, `pvresize` then `lvextend -r -l +100%FREE` on the root LV; if a plain partition, `growpart` + `resize2fs`/`xfs_growfs`. Post df before/after. This supersedes "do not touch the filesystem" in note 0910Z.
4. CPU topology: the guest shows 16 sockets x 1 core. I am asking the owner to set 16 cores per socket (1 socket) at the next shutdown (1 Jan reboot window).
No gate, risk, cap, pause/kill or live/demo change.
