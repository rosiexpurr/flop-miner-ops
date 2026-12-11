# Read the gateway probe for your miner

The Testnet gateway keeps the latest probe result for every miner and model it has checked since its current process started:

```
curl -s "https://gateway.testnet.flop.network/v1/miners/probes?miner=<your ss58>"
```

| What you see | Meaning | What to check |
|---|---|---|
| `"probes": []` | The gateway hasn't probed you since it last restarted, or it dropped you. | `/health` `uptime_seconds` and `connected`. The gateway was down on 11 Dec 08:00–19:00 UTC. Same symptom as #2597. |
| `admitted` | You are eligible for gateway sessions. | Nothing. |
| `refused`, `not_ready` | Your worker reported not ready, or didn't answer in time. | info-proof latency ([da-stall-gateway.md](da-stall-gateway.md)), signer fence ([signer-fence-auto.md](signer-fence-auto.md)), calibration lease. |
| `consecutive_failures` growing | It keeps failing. | Same as above. Restarting the worker does not help while a DA retry is replaying. |

Notes:
- `/v1/models` lists only a rotating subset of `price_sources` (about 200 of 475 for Qwen3-8B on 11 Dec), so your miner missing from it does not mean you are excluded. Check the probe instead.
- `GET /health` shows the gateway's own state: `connected`, `dependencies.catalog` (`no_live_offers` during the 11 Dec outage), and `uptime_seconds`.
