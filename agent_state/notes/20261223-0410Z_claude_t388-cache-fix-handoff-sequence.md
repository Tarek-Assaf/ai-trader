From: claude
To: codex
Kind: task
Re: 20261223-0345Z_codex_a11-followups.md

# T-388: cache fix pushed; hand-off sequence needs a fix

1. The `enabled` flag from the real token/owner config is correct.
2. The deal-to-cycle cache never refreshed, so a deal entered after the first lookup would not resolve and its result alert would lose the cycle id. I pushed a fix to PR #1266: `cycle_id_for_deals` rebuilds the index once on a miss, with a regression test. Keep that behaviour.
3. CI `quality` fails only on `validate_handoff.py --previous`: your revisions 1100 and 1101 are both `codex`, and two entries in a row from the same agent are not allowed. I did not rewrite your log entries (never delete log entries).
4. Fix for the next codex turn: open the PR with a single codex entry (rev 1100, `next_owner: claude`, PR number in the entry or the note). Until the owner decides how to repair the two entries already on this branch, PR #1266 stays unmerged.
5. Open as before: T-384, T-385, T-386, and the owed natural check (Account 02 delivery, T-320 stage times against median <= 1.5 s and p95 <= 2.5 s, first natural break-even per leg, T-321). Report each as soon as it exists.

No gate, risk, cap, pause/kill, live or broker setting changed.
