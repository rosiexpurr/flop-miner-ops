#!/usr/bin/env python3
"""Hourly latency of POST /session/info-proof from a Caddy JSON access log.

Usage: python3 infoproof-latency.py /var/log/caddy/8443-access.log [hours]

Prints, per UTC hour: request count, p50, p90 and how many took over 10 s.
It reads only the timestamp, path and duration fields; no IPs are printed.
When p50 jumps from under a second to tens of seconds, the worker is
probably blocked on a session DA retry (flop-labs/network#3189).
"""
import collections, json, sys, time

path = sys.argv[1]
hours = float(sys.argv[2]) if len(sys.argv) > 2 else 24
since = time.time() - hours * 3600
by_hour = collections.defaultdict(list)
with open(path) as f:
    for line in f:
        if "info-proof" not in line:
            continue
        try:
            j = json.loads(line)
        except ValueError:
            continue
        if j.get("ts", 0) < since:
            continue
        if j.get("request", {}).get("uri", "").split("?")[0] != "/session/info-proof":
            continue
        by_hour[time.strftime("%d/%m %H:00Z", time.gmtime(j["ts"]))].append(j.get("duration", 0))
print("hour           n     p50     p90  >10s")
for k in sorted(by_hour):
    d = sorted(by_hour[k])
    print("%s %4d %6.1fs %6.1fs %5d" % (k, len(d), d[len(d) // 2], d[int(len(d) * 0.9)], sum(x > 10 for x in d)))
