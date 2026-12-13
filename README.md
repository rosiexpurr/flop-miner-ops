# flop-miner-ops

Operator notes and small scripts from running one Flop Network Testnet miner (RTX A6000, Qwen3-8B) with its own chain node. Part of [RosieLabs](https://rosielabs.xyz), an independent lab; Flop is our first project.

Every number here was measured on our machine in December 2026. Each note links to the upstream issue where we reported it.

| Note | What it fixes |
|---|---|
| [db-cache.md](docs/db-cache.md) | A full-sync node imports 0.6 blocks/s and never catches up. `--db-cache 2048` or more gives 5–9 bps. |
| [wal-growth.md](docs/wal-growth.md) | A pruned node's RocksDB WAL grows ~130 MB/min and is freed only on restart (93 GB in 3 h). |
| [two-nodes.md](docs/two-nodes.md) | Restart a node without taking the miner offline: two nodes and one DNAT rule. |
| [signer-fence-auto.md](docs/signer-fence-auto.md) | Release the signer fence automatically, but only after the worker proved `finalized_success`. |
| [da-patch.md](docs/da-patch.md) | (Retired, 0.1.603 only) Local stopgap for #3189: DA retries in the background, 180 s timeout. info-proof went from 30–65 s to 0.6 s on our miner. |
| [restart-pitfalls.md](docs/restart-pitfalls.md) | Five ways a worker restart lost us sessions on 0.1.712, and the checks we run before restarting now. |
| [gateway-probes.md](docs/gateway-probes.md) | How to read `/v1/miners/probes` and what each result means. |
| [da-stall-gateway.md](docs/da-stall-gateway.md) | The gateway stops probing a healthy miner because info-proof hangs 30–120 s during DA retries. |

| Script | Use |
|---|---|
| [scripts/node-switch.sh](scripts/node-switch.sh) | Point the worker's RPC at node A or B. It refuses if the target node is behind. |
| [scripts/wal-check.sh](scripts/wal-check.sh) | WAL size and which column families never flushed. |
| [scripts/rpc-proxy.py](scripts/rpc-proxy.py) | A local stand-in that forwards to the public Testnet RPC while your node is down. |
| [scripts/fence-autoreconcile.sh](scripts/fence-autoreconcile.sh) | Timer job behind signer-fence-auto.md (units in [systemd/](systemd/)). |
| [patches/patch-da-readiness.py](patches/patch-da-readiness.py) | Applies the da-patch.md changes to a 0.1.603 bundle; refuses on any mismatch. Compose override in [patches/](patches/). |
| [scripts/infoproof-latency.py](scripts/infoproof-latency.py) | Hourly info-proof p50/p90 from a Caddy JSON access log. |
| [scripts/turn-overlap.py](scripts/turn-overlap.py) | `/session/turn` failure rate by how many other turns were in flight, from a Caddy JSON access log (#2394). |

Related reports by us: [#3324](https://github.com/flop-labs/network/issues/3324), [#2394 (numbers)](https://github.com/flop-labs/network/issues/2394#issuecomment-7671746243), [#3336](https://github.com/flop-labs/network/issues/3336), [#3183](https://github.com/flop-labs/network/issues/3183). Upstream issues these notes build on: [#3220](https://github.com/flop-labs/network/issues/3220) (we added numbers), [#3189](https://github.com/flop-labs/network/issues/3189), [#2597](https://github.com/flop-labs/network/issues/2597), [#2971](https://github.com/flop-labs/network/issues/2971).

Built with Claude (Anthropic). Not affiliated with Flop Labs. Use at your own risk; read a script before running it as root.

MIT License.
