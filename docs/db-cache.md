# A full-sync node that cannot catch up: raise `--db-cache`

Filed upstream as [flop-labs/network#3324](https://github.com/flop-labs/network/issues/3324).

**Symptom.** `Syncing 0.6 bps` with 20 peers and ~1 MiB/s download. The chain head moves at ~0.64 blocks/s, so the gap never closes.

**What we measured** (node-testnet v0.1.577, 6 vCPU Xeon E5-2683 v4, SSD, 9 Dec 2026):

- One import thread at ~97 % CPU, mostly in the kernel.
- `perf trace` for 8 s on that thread: 2,287 `pread64` calls, 6.67 s in total (83 % of the thread's time).
- Almost every read was the same 7,753,354-byte block in one STATE `.sst` file, 60–100 times per block.
- The RocksDB `LOG` shows a shared block cache of 1024 MiB / 3 split into 64 shards, so about 5.3 MiB per shard. A 7.4 MiB block never fits.

| `--db-cache` | import rate |
|---|---|
| 1024 (default) | 0.5–0.8 bps |
| 2048 | keeps up at head (10.7 MiB per shard) |
| 4096 | 8.9 bps right after restart, then 5–6 bps |
| 8192 | 5–6.5 bps, no further gain; makes the WAL problem much worse (see [wal-growth.md](wal-growth.md)) |

**Fix.** Add `--db-cache 2048` (or 4096 while catching up) to the node command. No resync is needed.
