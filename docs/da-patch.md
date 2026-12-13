# Local patch: stop DA retries from blocking readiness (worker 0.1.603)

Status: **retired.** We ran it from 11 Dec 2026 19:49 UTC until we moved to the official worker 0.1.710 on 12 Dec, and we run 0.1.712 without it today. The patch only matches the 0.1.603 bundle, and the script refuses anything else. Kept for the record. On 0.1.712 we set `SESSION_DA_TIMEOUT_MS=300000` in a compose override instead (see [restart-pitfalls.md](restart-pitfalls.md)).

Original status: a stopgap until Flop shipped a fix.

## Why
In stock 0.1.603, `/session/info`, `/session/info-proof`, `/session/offer` and `/session/open` all await the DA publisher's `checkReady()`. When a publication fails, `checkReady()` re-runs `publishEphemeral()` inline, calling `da-validator` once per failed blob with a 120 s timeout. While that runs, the miner answers nothing, so probes and buyers time out. Full analysis: #3189. Our measurements: [da-stall-gateway.md](da-stall-gateway.md).

## What the patch changes
[`patches/patch-da-readiness.py`](../patches/patch-da-readiness.py) makes two exact string replacements, each of which must match exactly once:
1. `checkReady()` starts retries in the background and returns at once. It reports ready while at most 3 publications are still pending.
2. The `da-validator` subprocess timeout goes from 120 s to 180 s.

If the bundle doesn't match, the script refuses to write anything.

## Apply
```
mkdir -p /opt/flop-miner/patch-da && cd /opt/flop-miner/patch-da
docker cp <worker-container>:/repo/sdk/miner-worker/miner-worker.mjs miner-worker.orig.mjs
python3 patch-da-readiness.py miner-worker.orig.mjs miner-worker.mjs
docker run --rm -v "$PWD":/p --entrypoint node ghcr.io/flop-labs/flop-core/miner-worker:v0.1.603 --check /p/miner-worker.mjs
cp docker-compose.patch-da.yml /opt/flop-miner/
docker compose --env-file miner.env -f docker-compose.miner.yml -f docker-compose.backend.yml -f docker-compose.patch-da.yml up -d worker
```
Restart when no session is in flight. The worker takes about 3 minutes to start serving again.

**Roll back:** run the same `up -d worker` command without `-f docker-compose.patch-da.yml`.

## Result on our miner (RTX A6000, Qwen3-8B)

| | before (11 Dec 18–19 UTC) | after (20–21 UTC) |
|---|---|---|
| info-proof p50 | 31–65 s | 0.6 s |
| info-proof p90 | 110–464 s | 0.7 s |
| requests > 10 s | 88–104 per hour | 0 |
| gateway probe | refused `not_ready` | admitted 13 min after restart |

In the first hour, 14 `da.reconstruct` runs finished between 120 and 180 s. Stock 0.1.603 would have counted every one of them as a failure.

## What it does not fix
- Between requests, `da-validator` still waits 8–60 s, apparently on provider rate limits, so some reads still fail at 180 s.
- `close.transcript` can still fail and is never resumed (#3209).
- Zero-turn force-opens still hold a slot for up to 3,600 blocks (#3329).

Credit: the approach follows the analysis and fix proposed by another operator in #3189.
