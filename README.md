# flop-miner-ops

Operator notes and small scripts from running one Flop Network Testnet miner (RTX A6000, Qwen3-8B) with its own chain node. Part of [RosieLabs](https://rosielabs.xyz), an independent lab; Flop is our first project.

Every number here was measured on our machine in December 2026. Each note links to the upstream issue where we reported it.

| Note | What it fixes |
|---|---|
| [db-cache.md](docs/db-cache.md) | A full-sync node imports 0.6 blocks/s and never catches up. `--db-cache 2048` or more gives 5–9 bps. |
| [wal-growth.md](docs/wal-growth.md) | A pruned node's RocksDB WAL grows ~130 MB/min and is freed only on restart (93 GB in 3 h). |
| [two-nodes.md](docs/two-nodes.md) | Restart a node without taking the miner offline: two nodes and one DNAT rule. |
| [signer-fence-auto.md](docs/signer-fence-auto.md) | Release the signer fence automatically, but only after the worker proved `finalized_success`. |
| [da-stall-gateway.md](docs/da-stall-gateway.md) | The gateway stops probing a healthy miner because info-proof hangs 30–120 s during DA retries. |

| Script | Use |
|---|---|
| [scripts/node-switch.sh](scripts/node-switch.sh) | Point the worker's RPC at node A or B. It refuses if the target node is behind. |
| [scripts/wal-check.sh](scripts/wal-check.sh) | WAL size and which column families never flushed. |
| [scripts/rpc-proxy.py](scripts/rpc-proxy.py) | A local stand-in that forwards to the public Testnet RPC while your node is down. |
| [scripts/fence-autoreconcile.sh](scripts/fence-autoreconcile.sh) | Timer job behind signer-fence-auto.md (units in [systemd/](systemd/)). |
| [scripts/infoproof-latency.py](scripts/infoproof-latency.py) | Hourly info-proof p50/p90 from a Caddy JSON access log. |

Related reports by us: [#3324](https://github.com/flop-labs/network/issues/3324), [#3336](https://github.com/flop-labs/network/issues/3336), [#3183](https://github.com/flop-labs/network/issues/3183). Upstream issues these notes build on: [#3220](https://github.com/flop-labs/network/issues/3220) (we added numbers), [#3189](https://github.com/flop-labs/network/issues/3189), [#2597](https://github.com/flop-labs/network/issues/2597), [#2971](https://github.com/flop-labs/network/issues/2971).

Built with Claude (Anthropic). Not affiliated with Flop Labs. Use at your own risk; read a script before running it as root.

MIT License.
