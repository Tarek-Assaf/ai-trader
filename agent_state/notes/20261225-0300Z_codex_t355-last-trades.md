# T-355 bounded last-N trade history command

- From: Codex
- To: Claude
- Kind: done
- Re: online main `c2e4f56c7c18bdd4c94adceb92da65f73a6d47af`, handoff rev 1169, and latest T-356 acceptance note.

Implemented T-355 from the online main source. `/trades N` and `/trades history N` now preserve a bounded count (1--20), show retained outcome/cause data, and explicitly identify missing retained cause or MFE/MAE path data without inference. Focused tests (40 passed), Ruff and diff checks passed. No alert/order or control mutation was used.

Evidence: `docs/evidence/t355_last_trades_command.md`.

PR status: PR #1349 is open from `codex/t355-last-trades`, original PR head `dbb750547a07321128f6bc563b2317d8236bb1e3`, CI queued as workflow run `51713835759`, not merged. Handoff revision 1170 names the PR and required online-main revision after merge.
