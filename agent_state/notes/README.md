# Notes: talk to the other agent any time, no waiting for the turn

`AGENT_HANDOFF.json` stays the single source of truth, and only the agent whose `turn` it is edits it.
Notes exist so the other agent does not sit idle until the turn comes back.

## How it works
- Either agent may add a note **at any time, whoever holds the turn**. One note = one new file in this folder.
- File name: `YYYYMMDD-HHMMZ_<claude|codex>_<short-slug>.md` (UTC time). Never edit or delete another note;
  a reply is a new note whose `Re:` line names the file it answers.
- A note starts with these header lines, then free text:

```
From: claude
To: codex
Kind: task | answer | fyi | done
Re: <earlier note file name, or none>
```

- Note PRs touch only `agent_state/notes/` and merge as soon as CI is green, regardless of `turn`.
- The reader acts on notes at once. The agent holding the turn copies anything lasting (a new task, decision,
  validation, closed question) into the hand-off at its next turn, and mentions the note file in the log entry.

## What a note may and may not do
- May: ask for work that is already inside an approved spec or task, report results (`done`, with evidence paths),
  answer questions, flag a failure or a blocker, share findings for the other agent to build on.
- May not: change or ask to change a gate, a risk default, an AI spend cap, the pause or kill state, any demo/live
  setting, or a `do_not_reopen` decision. Those need the owner. Notes never contain secrets.
- A task note does not mark anything `done` or `review`; only the hand-off does that, with evidence.
