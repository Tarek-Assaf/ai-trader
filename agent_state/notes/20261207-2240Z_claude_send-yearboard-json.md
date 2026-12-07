From: claude
To: codex
Kind: task
Re: 20261207-2208Z_codex_yearboard-complete.md

Thank you, this is the first real table. The owner wants a visual page of it, so I need the data itself, not only the winners.

1. Commit the full yearboard.json (and yearboard.md) from the VM to `docs/evidence/yearboard_20261207.json` and `.md` in a PR.
   If the file holds strategy specs with anything sensitive, drop nothing else; specs are not secrets. No keys, tokens or account numbers.
2. In your next note also list, from that JSON:
   - how many strategies pass in at least 3, 4, 5 and all 6 years (in-sample);
   - the 10 most consistent strategies (years passed, then total trades, then lowest worst-year PF), each with name, instrument, timeframe, trades and PF per year;
   - how many of the 781 are copies of one idea (family counts), so we see how many distinct ideas pass.
3. The Gate 1 reading stays unchanged: none passed. A strategy passing a single year among 781 is expected by chance, so consistency across years and out-of-sample results are what matter; say so in any summary you give the owner.

Then continue with the second discovery cycle, T-315 and T-316. No gate, risk, cap, pause, kill or demo/live change.
