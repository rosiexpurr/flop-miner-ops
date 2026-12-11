#!/usr/bin/env python3
"""Patch miner-worker 0.1.603 so DA retries no longer block the readiness path.

Usage:
  docker cp <worker-container>:/repo/sdk/miner-worker/miner-worker.mjs miner-worker.orig.mjs
  python3 patch-da-readiness.py miner-worker.orig.mjs miner-worker.mjs

Two changes, both exact string replacements that must match once:
1. DA checkReady(): retry failed publications in the background instead of
   awaiting them inline; report ready while at most 3 publications are pending
   (flop-labs/network#3189).
2. da-validator subprocess timeout 120 s -> 180 s (#3220).
Refuses to write anything if the input is not the expected 0.1.603 bundle.
"""
import sys

src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()
edits = [
    ("for(let e of this.failed){let r=this.retryBytes.get(e);if(!r)return!1;"
     "try{await this.retireClosedPublication(r)||await this.publishEphemeral(r)}catch{return!1}}return!0}",
     "for(let e of this.failed){let r=this.retryBytes.get(e);if(!r)return!1;"
     "if(!this.inflight.has(e))this.retireClosedPublication(r).then(x=>x||this.publishEphemeral(r)).catch(()=>{})}"
     "return this.failed.size<=3}"),
    ("async run(e,r=!1,i=12e4){let n={...process.env};delete n.DA_PUBLISHER_KEY",
     "async run(e,r=!1,i=18e4){let n={...process.env};delete n.DA_PUBLISHER_KEY"),
]
for old, new in edits:
    n = s.count(old)
    if n != 1:
        sys.exit(f"refusing: expected 1 match, found {n} for: {old[:60]}...")
    s = s.replace(old, new)
open(dst, "w").write(s)
print("patched ->", dst)
