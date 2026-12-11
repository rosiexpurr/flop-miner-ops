# Release the signer fence automatically, safely

Status: running on our miner since 11 Dec 2026 13:28 UTC. In the first 6 hours it saw 15 fenced checks and released the fence 6 times, all with HTTP 200. Every other check was `unresolved`, and the script left it alone.

## The problem
With miner-worker 0.1.603 the signer fence comes back several times a day. A websocket drop or a busy block during an evidence transaction is enough (#2971). While the fence is up, `/session/open` returns 503 and the miner earns nothing. Usually the transaction did land: the worker checks it itself and writes `lastAutoReconcile.outcome = finalized_success` to `GET /internal/signer-fence`. It then still waits for someone to POST `mode: reconcile`. At night, that can take hours.

## What the script does
[`scripts/fence-autoreconcile.sh`](../scripts/fence-autoreconcile.sh), every 2 minutes from a systemd timer ([`systemd/`](../systemd/)):

1. `GET /internal/signer-fence` from inside the worker container, with the worker's own `SESSION_AUTH_TOKEN`. The token is never printed.
2. Stops unless **all** of these hold:
   - `fenced` is `true`
   - `lastAutoReconcile.outcome` is `finalized_success`
   - `lastAutoReconcile.fenceSha256` equals the current `fenceSha256`, which is 64 hex characters
3. POSTs `{"expectedFenceSha256": <sha>, "mode": "reconcile"}`. The worker re-checks the chain before it releases the fence.
4. Logs one line per check to `/var/log/fence-autoreconcile.log`.

`unresolved`, `never_included` and any other outcome are left to the operator, because releasing a fence for a transaction that may still land risks a double submit.

## Install
```
cp scripts/fence-autoreconcile.sh /opt/flop-miner/ && chmod +x /opt/flop-miner/fence-autoreconcile.sh
cp systemd/fence-autoreconcile.* /etc/systemd/system/
systemctl daemon-reload && systemctl enable --now fence-autoreconcile.timer
```
Needs `jq` on the host. Set `WORKER` / `PORT` if your container or port differ.
To stop it: `systemctl disable --now fence-autoreconcile.timer`.
