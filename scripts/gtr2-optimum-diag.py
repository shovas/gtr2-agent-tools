r"""Plan H diagnostics for the `optimum` model (docs/optimum-implementation-plan-8.md, card T1): read-only tables from a full log.

Subcommands (each prints at most about 60 lines):
  laps       lap times per flying lap from the full log's lap changes (the driver's clock), mean and spread of laps 2 to 10
  timing     loop period (median, p95, p99, max) and the share of loops with a new telemetry frame
  received   plan H P0u/P0v/F7: what the game received against the loop's final command: brake at a zero command, throttle under 0.95
             at a full command held 0.5 s, exit throttle (0 to 4 s after each speed minimum) commanded, at the axis and in the game,
             and the read check columns (rc_*) when the log has them

Usage:
  scripts\.venv\Scripts\python.exe -I scripts\gtr2-optimum-diag.py laps|timing|received [FULL_LOG ...] [--latest N] [--laps 2-10]
A log is a path or a name under scripts\gtr2_ui\runs; --latest N takes the newest N full logs. Needs numpy (scripts\.venv).
"""
import argparse
import csv
import sys
from pathlib import Path

import numpy as np

RUNS = Path(__file__).resolve().parent / "gtr2_ui" / "runs"


def load(path):
    with open(path, encoding="utf-8") as f:
        rows = list(csv.DictReader(line for line in f if not line.startswith("#")))
    if not rows:
        sys.exit("%s: no rows" % path)
    cols = {}
    for k in rows[0]:
        try:
            cols[k] = np.array([float(r[k]) for r in rows])
        except (ValueError, TypeError):
            pass
    return cols


def need(c, *names):
    miss = [n for n in names if n not in c]
    if miss:
        sys.exit("missing column(s): %s" % ", ".join(miss))


def mmss(s):
    return "%d:%04.1f" % (s // 60, s % 60)


def lap_times(c):
    need(c, "t", "lap")
    t, lap = c["t"], c["lap"]
    ch = np.where(np.diff(lap) != 0)[0] + 1
    out = {}
    for a, b in zip(ch[:-1], ch[1:]):
        out[int(lap[a])] = t[b] - t[a]
    return out, int(lap[0])


def cmd_laps(c, lo, hi):
    times, first = lap_times(c)
    keys = sorted(times)
    if not keys:
        print("no complete lap")
        return
    start = keys[0]
    print("lap  (flying lap n = lap - %d)   time" % start)
    sel = []
    for k in keys:
        n = k - start + 1      # first complete lap after the out lap counts as flying lap 1
        print("%3d  flying %2d  %s" % (k, n, mmss(times[k])))
        if lo <= n <= hi:
            sel.append(times[k])
    if sel:
        a = np.array(sel)
        print("flying laps %d-%d: n %d, mean %s, best %s, sd %.2f s" % (lo, hi, len(a), mmss(a.mean()), mmss(a.min()), a.std(ddof=1) if len(a) > 1 else 0.0))
    allf = np.array([times[k] for k in keys])
    print("all flying laps: n %d, mean %s" % (len(allf), mmss(allf.mean())))


def cmd_timing(c):
    need(c, "t", "game_dt")
    dt = np.diff(c["t"]) * 1000.0
    print("loop period ms: median %.1f p95 %.1f p99 %.1f max %.1f (n %d)" % (np.median(dt), np.percentile(dt, 95), np.percentile(dt, 99), dt.max(), len(dt)))
    fresh = np.mean(np.diff(c["game_dt"]) != 0)
    print("loops with a new telemetry frame: %.3f" % fresh)


def flying(c, lo, hi):
    _, _ = lap_times(c)
    lap = c["lap"]
    ch = np.where(np.diff(lap) != 0)[0] + 1
    start = int(lap[ch[0]]) if len(ch) else int(lap[0])
    n = lap - start + 1
    return (n >= lo) & (n <= hi)


def held(t, cond):
    out, a = np.zeros(len(t)), t[0]
    for i in range(len(t)):
        if not cond[i]:
            a = t[i]
        out[i] = t[i] - a
    return out


def cmd_received(c, lo, hi):
    need(c, "t", "cmd_duty", "cmd_brake", "pos_duty", "pos_brake", "g_throttle", "vx", "vz")
    fl = flying(c, lo, hi)
    t = c["t"]
    nl = max(1, len(set(c["lap"][fl])))
    dtm = np.median(np.diff(t))
    per = lambda m: m.sum() * dtm / nl
    hd = held(t, c["cmd_duty"] >= 0.99)
    hb = held(t, c["cmd_brake"] <= 0.0)
    k = fl & (hd > 0.5) & (hb > 0.5)
    print("flying laps %d-%d (%d laps); full command, zero brake, both held > 0.5 s: %.1f s a lap" % (lo, hi, nl, per(k)))
    print("  axis brake > 0.01: %.2f s a lap (max %.2f); axis throttle < 0.95: %.2f s a lap"
          % (per(k & (c["pos_brake"] > 0.01)), c["pos_brake"][k].max() if k.any() else 0.0, per(k & (c["pos_duty"] < 0.95))))
    v = np.hypot(c["vx"], c["vz"])
    ex = np.zeros(len(t), bool)
    for i in np.where(fl)[0]:
        j0, j1 = np.searchsorted(t, t[i] - 2), np.searchsorted(t, t[i] + 2)
        if v[i] == v[j0:j1].min() and v[i] < 55:
            ex[i:np.searchsorted(t, t[i] + 4)] = True
    ex &= fl
    sh = lambda a: (np.mean(a[ex] >= 0.95), np.mean((a[ex] > 0.05) & (a[ex] < 0.95)))
    print("exits (0 to 4 s after each minimum, %.1f s a lap): full / part throttle" % per(ex))
    for name in ("cmd_duty", "pos_duty", "g_throttle"):
        f_, p_ = sh(c[name])
        print("  %-10s %.2f / %.2f" % (name, f_, p_))
    if "rc_reads" in c:
        r = c["rc_reads"][fl]
        reads = r[-1] - r[0] if len(r) else 0
        print("read check (axis reads that differ from the published command), flying laps:")
        for name in ("rc_steer", "rc_duty", "rc_brake"):
            x = c[name][fl]
            m = x[-1] - x[0] if len(x) else 0
            print("  %-9s %d of %d reads (%.3f), largest difference %.3f" % (name, m, reads, m / max(1, reads), c[name.replace("rc_", "rc_d")][fl].max()))
    else:
        print("no read check columns (log older than plan H F7)")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("sub", choices=("laps", "timing", "received"))
    ap.add_argument("logs", nargs="*")
    ap.add_argument("--latest", type=int, default=0)
    ap.add_argument("--laps", default="2-10")
    a = ap.parse_args()
    lo, hi = (int(x) for x in a.laps.split("-"))
    paths = [Path(p) if Path(p).exists() else RUNS / p for p in a.logs]
    if a.latest:
        paths += sorted(RUNS.glob("full_*.csv"), key=lambda p: p.stat().st_mtime)[-a.latest:]
    if not paths:
        sys.exit("no log given")
    for p in paths:
        print("== %s" % p.name)
        c = load(p)
        {"laps": lambda: cmd_laps(c, lo, hi), "timing": lambda: cmd_timing(c), "received": lambda: cmd_received(c, lo, hi)}[a.sub]()


if __name__ == "__main__":
    main()
