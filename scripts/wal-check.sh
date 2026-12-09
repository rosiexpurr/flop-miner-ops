#!/usr/bin/env bash
# Show how much RocksDB write-ahead log a Substrate node is holding, and which column
# families have not flushed since the node opened (they pin every WAL file).
# Usage: wal-check.sh /path/to/base-path/chains/<chain>/db/full
set -euo pipefail
D=${1:?path to db/full}
n=$(ls "$D"/*.log 2>/dev/null | wc -l)
sz=$(du -ch "$D"/*.log 2>/dev/null | tail -1 | cut -f1)
sst=$(du -ch "$D"/*.sst 2>/dev/null | tail -1 | cut -f1)
echo "WAL: $n files, $sz   SST: $sst"
echo "flushes per column family in the current LOG (no line = never flushed):"
grep -oE "\[col[0-9]+\] \[JOB [0-9]+\] Flushing memtable" "$D/LOG" 2>/dev/null \
  | grep -oE "col[0-9]+" | sort -V | uniq -c || echo "  (none)"
