#!/usr/bin/env python3
"""How often /session/turn fails, by how many other turns were in flight when it arrived.

Reads a Caddy JSON access log (one object per line, the default `format json`) for the
reverse proxy in front of the miner worker. A turn's start is `ts - duration`. "Overlap"
is the number of other /session/turn requests still running at that moment.

Why: the backend runs one generation at a time and the worker gives each turn 60 s from
admission (flop-labs/network#2394, #2290). A turn queued behind one or two others often
runs out of time even though the GPU is healthy.

Usage:
  python3 turn-overlap.py /var/log/caddy/access.log            # whole file
  python3 turn-overlap.py /var/log/caddy/access.log --hours 24
  python3 turn-overlap.py access.log --since 2026-12-12T11:40   # UTC
Read-only. Standard library only.
"""
import argparse, bisect, calendar, collections, json, sys, time


def load(path, since):
    turns = []
    with open(path, "rb") as f:
        for raw in f:
            if b"/session/turn" not in raw:
                continue
            try:
                d = json.loads(raw)
                uri = d["request"]["uri"]
                end, dur, status = float(d["ts"]), float(d["duration"]), int(d["status"])
            except (ValueError, KeyError, TypeError):
                continue
            if not uri.startswith("/session/turn") or end - dur < since:
                continue
            turns.append((end - dur, end, status, dur))
    turns.sort()
    return turns


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("log")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--hours", type=float, help="only the last N hours")
    g.add_argument("--since", help="UTC start, e.g. 2026-12-12T11:40")
    ap.add_argument("--timeout", type=float, default=59.0,
                    help="a failed turn at least this long counts as a deadline hit (default 59 s)")
    a = ap.parse_args()

    since = 0.0
    if a.hours:
        since = time.time() - a.hours * 3600
    elif a.since:
        since = calendar.timegm(time.strptime(a.since[:16], "%Y-%m-%dT%H:%M"))

    turns = load(a.log, since)
    if not turns:
        sys.exit("no /session/turn lines found")

    starts = [t[0] for t in turns]
    buckets = collections.defaultdict(lambda: [0, 0])
    solo_ok = []
    for i, (s, e, status, dur) in enumerate(turns):
        # turns that started earlier and were still running when this one arrived
        lo = bisect.bisect_left(starts, s - 600)
        overlap = sum(1 for j in range(lo, i) if turns[j][1] > s)
        k = min(overlap, 3)
        buckets[k][0] += 1
        if status >= 500 and dur >= a.timeout:
            buckets[k][1] += 1
        if overlap == 0 and status == 200:
            solo_ok.append(dur)

    fmt = lambda t: time.strftime("%Y-%m-%d %H:%M", time.gmtime(t))
    print(f"{len(turns)} turns, {fmt(turns[0][0])} -> {fmt(turns[-1][1])} UTC\n")
    print("overlap  turns  deadline-hit  rate")
    for k in sorted(buckets):
        n, bad = buckets[k]
        label = f"{k}+" if k == 3 else str(k)
        print(f"{label:>7}  {n:>5}  {bad:>12}  {100 * bad / n:>3.0f}%")
    if solo_ok:
        solo_ok.sort()
        p = lambda q: solo_ok[min(len(solo_ok) - 1, int(len(solo_ok) * q))]
        print(f"\nturns alone that succeeded: n={len(solo_ok)}, p50 {p(.5):.0f} s, p90 {p(.9):.0f} s")
    other = collections.Counter(t[2] for t in turns)
    print("status codes:", dict(sorted(other.items())))


if __name__ == "__main__":
    main()
