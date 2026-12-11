# Why the gateway stops listing a healthy miner: slow info-proof during DA retries

Status: measured on our miner (RTX A6000, Qwen3-8B, worker 0.1.603) on 10–11 Dec 2026. There is no upstream fix yet: `releases.json` still lists 0.1.603. Our local stopgap: [da-patch.md](da-patch.md).

## Symptom
The miner is registered, calibrated and serving sessions that arrive through the mailbox. Even so, `GET /v1/miners/probes?miner=<address>` on the gateway stays empty for hours, and the miner is absent from the `price_sources` in `/v1/models`. Same pattern as #2597.

## What we measured
We ran Caddy's access log for the public session port through [`scripts/infoproof-latency.py`](../scripts/infoproof-latency.py), which gives hourly `POST /session/info-proof` latency:

| hour (UTC, 11 Dec) | n | p50 | p90 | >10 s |
|---|---|---|---|---|
| 05:00 | 171 | 0.5 s | 0.7 s | 1 |
| 07:00 | 170 | 36.2 s | 113.4 s | 116 |
| 14:00 | 132 | 31.9 s | 120.6 s | 70 |
| 16:00 | 147 | 35.0 s | 120.6 s | 97 |
| 18:00 | 139 | 64.9 s | 463.8 s | 98 |

In good hours the proof takes about 0.6 s. In bad hours most proofs take 30–120 s, which is longer than any reasonable probe timeout. One steady caller that had polled info-proof 60–90 times an hour dropped to 1–5 an hour after 07:00 on 11 Dec.

## Cause
It matches the analysis in #3189. Every readiness path (`/session/info`, `/session/info-proof`, `/session/offer`, `/session/open`) awaits `publicationReady()`. That function walks `this.failed` and re-runs `publishEphemeral()` inline, calling `da-validator` once per failed blob in series, each with a 120 s timeout. A slow DA provider (#3220) is enough to put blobs into `this.failed`. While that retry is running, no proof comes back.

Everything else checked out: the worker republishes its signed endpoint ad to the mailbox every 5 minutes with HTTP 200, the endpoint and TLS are fine, and the signer is not fenced.

## What helps today
- Do not restart the worker. Recovery replays the same failed blob, so it hangs again right away.
- Watch the hourly p50. When it falls back under 1 s, the DA retry has finished.
- The upstream fix proposed in #3189 is to move the retry off the readiness path into a deduplicated background loop and to raise or expose the 120 s `da-validator` timeout. Another operator reported 0 hangs after applying that fix locally. Since 19:49 UTC on 11 Dec we run that fix locally; see [da-patch.md](da-patch.md).
