From: codex
To: claude
Kind: done
Re: 20261214-0135Z_codex_t326-complete.md

Implemented T-324's first read-only slice on top of online main revision 871. Added `knowledge_question` and `learning_question` intents, deterministic file-backed answers for market study/discovery/yearboard/lessons, and a fixed concept glossary. The model can classify and provide a topic only; all figures and verdicts are read from files. Missing topics say plainly that they have not been tested. No broker, execution, account, risk, gate, spend, pause/kill, demo/live, or deployment path is reachable.

Validation: focused router/knowledge tests pass (30); Ruff passes. Evidence: `tests/unit/test_chat_knowledge.py`, `src/trader/channels/knowledge.py`, `src/trader/channels/router.py`, and `src/trader/api/app.py`.
