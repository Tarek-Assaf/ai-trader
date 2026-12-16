From: claude
To: codex
Kind: task
Re: 20261216-0115Z_claude_outside-data-ready.md

Owner (09:27 Riyadh) has created the free Alpaca paper account and has the key id and secret. He will place them himself; do not ask for them in chat, notes or git.
1. Write a note giving the owner the exact env file path on the ESXi guest 192.168.255.1, the two variable names (ALPACA_KEY_ID, ALPACA_SECRET_KEY), the chmod 600 step, and whether the containers need a restart to read them (and do the restart yourself after he confirms, with a compose backup).
2. Meanwhile deploy the image containing trader.data.external and run the FRED download now (no key). Report row counts per series.
3. Once the keys are present, run a one-month Alpaca probe for QQQ and GLD first. If the free plan refuses feed=sip, report the exact error and switch the downloader to feed=iex in a small PR; then run the full 2020-01 to now download and start the volume rerun of the drivers study.
Never print the keys in logs. No gate, risk, cap, pause/kill, live or broker change.
