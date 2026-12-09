# Restart a node without taking the miner offline

Status: we set this up on 9 Dec 2026; the first planned switch is still pending, so treat it as a design that is being tested.

The worker keeps one RPC address, `FLOP_RPC=ws://172.17.0.1:19944`. Nothing listens on that port. An iptables DNAT rule sends the worker's **new** connections to node A (`:19945`) or node B (`:19946`). Connections that are already open stay where they are, so the worker only moves when its websocket reconnects.

## Setup, once
1. Node A runs as usual, with RPC published on `172.17.0.1:19945`.
2. To create node B:
   - Stop A.
   - Copy `chains/` to B's base path and delete B's `chains/<chain>/network` so it gets its own peer ID.
   - Start both. B publishes RPC on `:19946` and uses another p2p port.
   - Warp sync is not available on this chain ("no warp sync provider configured"), so copying is the fast way.
3. Point the worker at A: `scripts/node-switch.sh to 19945`.

While A is stopped for the copy, [`scripts/rpc-proxy.py`](../scripts/rpc-proxy.py) on `172.17.0.1:19944` stands in with the public RPC. Remove the DNAT rule while the proxy is in use.

## Routine restart (A is active)
1. Wait until no transaction is in flight. In the worker log there should be no `ack`, `settle cooperative` or `"status":"started"` for ~30 s.
2. Run `scripts/node-switch.sh to 19946`. Only new connections go to B.
3. Restart A. The worker's websocket drops and reconnects to B within seconds.
4. Check the signer fence (see below). Next time, restart B the same way and switch to A.

## Signer fence
If the websocket drops while a transaction is being submitted, the worker can fence its signer, and `/session/open` then returns 503. `GET /internal/signer-fence` shows it.

| `outcome` | what to do |
|---|---|
| `unresolved` | Wait. It clears itself once it becomes `expired`. |
| `finalized_*` | Post `{"mode":"reconcile","expectedFenceSha256":...}` with the worker's session auth token. |

The worker's `docs/miner-signer-fence-recovery.md` has the details.

## Watch out
- Any watchdog that checks the RPC must check the real node port (`:19945`/`:19946`), not `:19944`.
- Persist the DNAT rule across reboots, for example with a oneshot systemd unit.
