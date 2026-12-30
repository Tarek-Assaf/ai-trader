# T-419 Stage 0 ESXi / Ubuntu report

Checked 2026-12-29T22:44Z against the active ESXi guest **192.168.255.1** (the former 192.168.187.50 guest was not probed).

- Guest: 8 vCPU, ~29.8 GiB RAM, 8 GiB swap, 200 GB disk (99 GB LVM root, 42 GB free / 56% used).
- OS/runtime: Ubuntu 26.04.1 LTS, kernel 7.0.0-44-generic, Docker 29.1.3, Docker service active.
- Time/network: NTP synchronized; measured clock offset ~0.19 ms. Capital.com demo root TCP connect 38.7 ms, total HTTP 234.5 ms (HTTP 400 is expected without an authenticated route). ngrok local API reachable with one HTTPS tunnel.
- Deployment: `ai-trader` image `a252f223bc3aee38876d79cc13f40de86ea70009`, up 12 hours, restart count 0; `ai-ngrok` up 4 days, restart count 0. App health is healthy, paper/demo, live disabled; DB and Redis reachable; recorder fresh, feed_stalled=false, reconnects=0, rejected_candles=0.
- Market/runtime: `TRADEABLE,CLOSED`, expected_open=true. The Telegram snapshot supplied by the owner reported Account 02 `broker_state_mismatch`; this is not reproduced in the current health payload or bounded account log tail, so it needs an account-specific reconciliation/status proof before any state-changing action.
- ESXi host free capacity is not visible from inside the guest. The owner/vCenter must provide that read-only metric if required.

Section 9 target is 16 vCPU / 32 GB / 250 GB SSD/NVMe (minimum 8 / 16 GB / 150 GB). If resizing is chosen: snapshot, shut down guest, edit ESXi VM settings, power on; then Codex can grow the partition/filesystem and verify. Recommended reservation, latency sensitivity high, open-vm-tools, paravirtual SCSI, VMXNET3, swap, NTP, Docker log rotation, and off-box backup proof remain required.
