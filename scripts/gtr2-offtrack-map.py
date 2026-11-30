#!/usr/bin/env python3
"""Off-tracks per session and where they happen, from the paired runner's records and signal logs.

An off-track is a track-limit event of the driver: all four tyres wholly beyond the same boundary line (geometry only, never the
road surface). A clean lap has none and no impact. The headline reliability number is therefore NOT "the session finished" but
off-tracks per timed lap, which must be zero. Every signal log's first line lists the events as (start second, duration) pairs.

Usage (from the repo, signal logs and records live in scripts/gtr2_ui/runs):
  python -I scripts\\gtr2-offtrack-map.py                       every model, one line each
  python -I scripts\\gtr2-offtrack-map.py --model designed-nomem  one model, plus the 100 m cells where its off-tracks happen
  python -I scripts\\gtr2-offtrack-map.py --log paired_achieved.jsonl   only the records of one batch
Standard library only.
"""
from __future__ import annotations

import argparse
import ast
import bisect
import collections
import csv
import json
import re
from pathlib import Path

RUNS = Path(__file__).resolve().parent / "gtr2_ui" / "runs"


def sessions(log: str | None):
    files = [RUNS / log] if log else sorted(RUNS.glob("paired_*.jsonl"))
    for f in files:
        if not f.exists():
            continue
        for line in f.read_text(encoding="utf8", errors="replace").splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if not r.get("model") or not r.get("signals"):
                continue
            sig = RUNS / r["signals"]
            if not sig.exists():
                continue
            lines = sig.read_text(encoding="utf8", errors="replace").splitlines()
            m = re.search(r"track limits (\[.*?\]) impacts (\[.*?\])(?: depths (\[.*\]))?\s*$", lines[0]) if lines else None
            if not m:
                continue
            depths = ast.literal_eval(m.group(3)) if m.group(3) else []      # metres beyond the line per event (logged since 29 Nov; older logs have none)
            yield r, ast.literal_eval(m.group(1)), ast.literal_eval(m.group(2)), lines, depths


def impact_loss(rows, ts, t: float) -> float:
    """Speed lost to an impact beyond what the braking before it predicts, in m/s: 0 for a seam or a kerb (one spike, no lasting speed change), large for a wall or a car.
    Before: speed 0.3 to 0.1 s ahead of the spike and its trend over the second before (only braking counts); after: the lowest speed 0.1 to 1.0 s later."""
    def at(a, b):
        i, j = bisect.bisect_left(ts, a), bisect.bisect_right(ts, b)
        return [float(x["speed"]) for x in rows[i:j]]
    pre, early, post = at(t - 0.3, t - 0.1), at(t - 1.1, t - 0.9), at(t + 0.1, t + 1.0)
    if not pre or not post:
        return 0.0
    v0 = sum(pre) / len(pre)
    trend = min(0.0, v0 - sum(early) / len(early)) if early else 0.0      # m/s lost over the second before the spike (braking), never a gain
    return max(0.0, v0 + trend - min(post))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model")
    ap.add_argument("--log")
    ap.add_argument("--hit-loss", type=float, default=4.0, help="speed loss in m/s beyond the braking trend over which an impact counts as a real hit; below it the impact is a seam or kerb")
    ap.add_argument("--cell", type=float, default=100.0, help="cell size in metres for the location table")
    args = ap.parse_args()
    per = collections.defaultdict(lambda: [0, 0, 0, 0.0, 0, 0, 0])      # sessions, events, sessions with none, seconds off, impacts, finished, seams and kerbs
    dep = collections.defaultdict(list)      # metres beyond the line, per model      # sessions, events, sessions with none, seconds off, impacts, finished
    cells = collections.Counter()
    secs = collections.Counter()
    for r, ev, im, lines, depths in sessions(args.log):
        m = r["model"]
        if args.model and m != args.model:
            continue
        s = per[m]
        s[0] += 1
        s[1] += len(ev)
        s[2] += not ev
        s[3] += sum(d for _, d in ev)
        rws = list(csv.DictReader(lines[1:]))
        tss = [float(x["t"]) for x in rws]
        real = [i for i in im if impact_loss(rws, tss, i[0]) >= args.hit_loss]
        s[4] += len(real)
        s[6] += len(im) - len(real)
        s[5] += r.get("outcome") is None
        dep[m] += [d for d in depths if d is not None]
        if args.model:
            rows = list(csv.DictReader(lines[1:]))
            ts = [float(x["t"]) for x in rows]
            for t, d in ev:
                i = min(bisect.bisect_left(ts, t), len(rows) - 1)
                key = (round(float(rows[i]["x"]) / args.cell) * int(args.cell), round(float(rows[i]["z"]) / args.cell) * int(args.cell))
                cells[key] += 1
                secs[key] += d
    print("%-28s %5s %9s %11s %9s %8s %5s %9s %8s %8s %9s" % ("model", "sess", "off-tracks", "per session", "none", "impacts", "seams", "finished", "s/event", "mean m", "max m"))
    for m, s in sorted(per.items()):
        d = dep[m]
        print("%-28s %5d %9d %11.1f %9d %8d %5d %9d %8.1f %8s %9s" % (m, s[0], s[1], s[1] / s[0], s[2], s[4], s[6], s[5], s[3] / max(s[1], 1), "%.2f" % (sum(d) / len(d)) if d else "-", "%.2f" % max(d) if d else "-"))
    print("(impacts = real hits, speed lost beyond the braking trend; seams = seam or kerb spikes with no lasting loss. mean m / max m: how far beyond the line, from the sessions that logged it; a farther excursion is worse than a near one)")
    if args.model:
        print("\noff-tracks by %.0f m cell (x, z): events, seconds off" % args.cell)
        for k, v in cells.most_common(12):
            print("  %-14s %4d %6.0f" % (k, v, secs[k]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
