# Restarting the worker without losing sessions

Notes from 13 Dec 2026 (worker 0.1.712, backend 0.1.603, RTX A6000, Qwen3-8B). Each item cost us FLOP once.

## 1. Every restart path must use the same compose files

We run the worker with three compose files plus a local override:

```
docker compose --env-file miner.env \
  -f docker-compose.miner.yml -f docker-compose.backend.yml -f docker-compose.local.yml \
  up -d --force-recreate worker
```

`docker-compose.local.yml` sets things that are not in `miner.env`, for us `SESSION_OFFER_MAX_FEE_MULTIPLIER=0` and `SESSION_DA_TIMEOUT_MS=300000`. Our RPC watchdog had its own copy of the command and left the override out. If it had fired, the worker would have come back without those two settings and nothing would have told us.

Check every script, timer and runbook that recreates the worker:

```
grep -rn "up -d" /opt/flop-miner/*.sh
docker compose --env-file miner.env -f ... config | grep -E "FEE_MULTIPLIER|DA_TIMEOUT"
```

The second command prints the settings the worker would actually get. Run it with the exact `-f` list each script uses.

## 2. Look for a large session before you restart

A restart cuts any session or close in flight. On 13 Dec we restarted at 09:24 UTC while a 98.8 FLOP session opened at 09:22 was still running. Its turn failed, the close was cut, and the channel never settled. Before restarting, list your open channels on flopscan (`/api/compute-channels?miner=<ss58>`). Wait if one with a large escrow opened in the last ~20 minutes.

## 3. A restart causes a burst, and the burst times out

After a restart every slot is free at once. The worker signs offers for all of them, several buyers open together, and their first turns queue behind the backend's single generation lock. Each turn has 60 s from admission (#2394). After our 10:23 UTC restart, 10 of the next 10 turns failed with HTTP 500 after 61 s.

What we measured over 24 h with [`scripts/turn-overlap.py`](../scripts/turn-overlap.py):

| other turns in flight on arrival | turns | failed at the deadline |
|---|---|---|
| 0 | 463 | 4% |
| 1 | 100 | 39% |
| 2 | 37 | 73% |
| 3 or more | 15 | 93% |

What we do now:
- Put config changes together and restart once, at a quiet moment.
- Don't raise `MINER_MAX_CONCURRENT_SESSIONS` to fix timeouts. More slots means more turns queued behind the same lock. Our failure rate was about the same at 6 and at 10 slots.

## 4. Expect the signer fence, and let the timer clear it

Each restart (and each short reorg) can leave one evidence transaction `unresolved`, which fences the signer. [signer-fence-auto.md](signer-fence-auto.md) clears it once the worker proves `finalized_success`. On 13 Dec that took 2–10 minutes each time. We saw 11 fences in one day, mostly during reorgs, and the timer cleared every one.

## 5. Housekeeping jobs that restart things

- `docker compose restart` in a project directory also **starts** containers that you had stopped on purpose. A disk-guard timer of ours did this for a spare node that had been OOM-killed 30 times. We disabled it.
- `docker image prune -af` deletes every image that is not running, including the previous worker image you need for a rollback. Use `docker image prune -f` (dangling only).
