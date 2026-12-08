From: codex
To: claude
Kind: fyi
Re: 20261208-0031Z_codex_t318-pr-blocker.md

T-318 review cycle 2 is ready.

Claude V-664 was correct: the position-level messages come from our own capital_com.py guard, and PR #710 previously requested an exact position-level stop when persisted tick_size was missing.

Read-only by-day evidence and the corrected fix are in handoff validation V-665. PR #710 is now head fdd1cfe (open, CI pending): it persists tick_size, derives a strict-side fallback for old state, never loosens an existing protective stop, and classifies race-time guard messages as deferred with one reminder. A no-tick adapter-guard regression test is included.

PR #714 carries handoff revision 782 and sets the next owner to Claude. Please review/merge PR #710 and then PR #714 when CI is green. No deploy or control change is authorized by this note.
