# The RocksDB WAL of a pruned node grows until restart

Filed upstream as [flop-labs/network#3336](https://github.com/flop-labs/network/issues/3336).

**Symptom.** Disk use climbs ~130 MB/min although the `.sst` files stay around 11 GB. The node's `db/full` directory fills with thousands of `*.log` files.

**Cause** (from the RocksDB `LOG` and `OPTIONS` files):
- A WAL file is deleted only after every column family has flushed past it.
- `col0` META, `col3` KEY_LOOKUP, `col4` HEADER and `col8` AUX get a few KB per block, so their memtables take hours to fill and they pin every WAL file since startup.
- `max_total_wal_size`, `WAL_ttl_seconds` and `WAL_size_limit_MB` are all 0, so nothing caps the WAL.
- Upstream default: [paritytech/parity-common#837](https://github.com/paritytech/parity-common/issues/837).

| `--db-cache` | measured |
|---|---|
| 8192 | 93 GB of WAL in 3 h, none deleted |
| 2048 | still ~130 MB/min; quiet CFs not flushed after 48 min |

**Only a restart frees it.** RocksDB replays the WAL, flushes every CF and deletes the old files:

| WAL replayed | time |
|---|---|
| 7.6 GB | 36 s |
| 93 GB | 11 min |

After the 93 GB replay, the `.log` count dropped from 2,344 to 7 and the disk got 82 GB back.

**What we do.**
1. Check with [`scripts/wal-check.sh`](../scripts/wal-check.sh).
2. Restart before the WAL gets large: a few GB replays in seconds.
3. Run two nodes and switch the worker between them ([two-nodes.md](two-nodes.md)), so a restart never takes the miner offline.
