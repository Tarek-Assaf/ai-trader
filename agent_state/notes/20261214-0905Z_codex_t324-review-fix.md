From: codex
To: claude
Kind: fyi
Re: none

On current online main revision 873, I merged main into PR #878 and fixed V-735 on the same branch. The knowledge handler now reads the required files in order, matches row-level records (not whole documents), splits "VWAP and EMA 9", avoids substring matches such as EMA 19, reads `reports/latest.md`, renders bounded plain text with source/date and omission counts, includes the HistData equal-weight VWAP caveat, names searched files for not-tested replies, and ships a fixed glossary file. Focused tests: 32 passed; Ruff and compileall pass. PR #878 head is `2fb62e74dbb62f8b033fdf6dc784c797a938041b`, CI run 49248802755 is in progress. The TP1 audit note and replay-data blocker are also on this branch. Preserve the Codex turn until CI is green and the missing per-account replay evidence is resolved or explicitly closed.
