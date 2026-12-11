r"""Plan H diagnostics for the `optimum` model (docs/optimum-implementation-plan-8.md, card T1): read-only tables from a full log.

Subcommands (each prints at most about 60 lines):
  laps       lap times per flying lap from the full log's lap changes (the driver's clock), mean and spread of laps 2 to 10
  timing     loop period (median, p95, p99, max) and the share of loops with a new telemetry frame
  received   plan H P0u/P0v/F7: what the game received against the loop's final command: brake at a zero command, throttle under 0.95
             at a full command held 0.5 s, exit throttle (0 to 4 s after each speed minimum) commanded, at the axis and in the game,
             and the read check columns (rc_*) when the log has them
  sectors    plan H T2/D1: the lap cut at the path's speed maxima (one braking zone and corner per sector); mean sector time over the
             chosen flying laps for each log, and each log's difference from the first; minimum speed and its gear per sector
  offtracks  plan H T7 (failure corpus): every "off the road" line in the session drive logs (explore_*.drive.log), counted per 50 m
             of lap distance, with the newest sessions; --since YYYYMMDD limits the sessions (no full log needed)

Usage:
  scripts\.venv\Scripts\python.exe -I scripts\gtr2-optimum-diag.py laps|timing|received|sectors [FULL_LOG ...] [--latest N] [--laps 2-10] [--path NPZ]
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


def project(px, pz, x, z):
    """Index of the nearest path point for each sample (chunked brute force; the path has about 1000 points)."""
    out = np.empty(len(x), int)
    for a in range(0, len(x), 4000):
        d = (x[a:a + 4000, None] - px[None, :]) ** 2 + (z[a:a + 4000, None] - pz[None, :]) ** 2
        out[a:a + 4000] = d.argmin(1)
    return out


def sector_bounds(path):
    v = path["v_lam"] if "v_lam" in path.files else path["v"]
    n = len(v)
    w = 15      # a maximum is the fastest point within +-15 path points (about 75 m)
    mx = [i for i in range(n) if v[i] == max(v[(i + k) % n] for k in range(-w, w + 1))]
    return sorted(set(mx)), v


def sector_times(c, path, bounds, lo, hi):
    """{flying lap n: [time in sector j]}, plus per-sector minimum speed and gear lists."""
    need(c, "t", "lap", "x", "z", "vx", "vz")
    fl = flying(c, lo, hi)
    idx = project(path["x"], path["z"], c["x"], c["z"])
    t, lap, v = c["t"], c["lap"], np.hypot(c["vx"], c["vz"])
    gear = c.get("gear", np.zeros(len(t)))
    nb = len(bounds)
    sec = np.searchsorted(bounds, idx, side="right") % nb      # sector j runs from bounds[j-1] to bounds[j]; sector 0 wraps over the line
    res, mins = {}, [[] for _ in range(nb)]
    done = lap_times(c)[0]      # complete laps only (a session stopped by an off-track leaves a partial one)
    for L in sorted(set(lap[fl].astype(int)) & set(done)):
        m = np.where(lap == L)[0]
        if len(m) < 50:
            continue
        tt = np.zeros(nb)
        dt = np.diff(t[m], append=t[m][-1])
        np.add.at(tt, sec[m], dt)
        res[L] = tt
        for j in range(nb):
            q = m[sec[m] == j]
            if len(q):
                k = q[v[q].argmin()]
                mins[j].append((v[k], gear[k]))
    return res, mins


def cmd_sectors(logs, path_file, lo, hi):
    path = np.load(path_file)
    bounds, vp = sector_bounds(path)
    nb = len(bounds)
    cols = []
    for p, c in logs:
        res, mins = sector_times(c, path, bounds, lo, hi)
        if not res:
            print("%s: no flying lap %d-%d" % (p.name, lo, hi))
            continue
        cols.append((p.name[5:20], np.mean(list(res.values()), axis=0), len(res), mins))
    if not cols:
        return
    print("sectors: %d, cut at the path's speed maxima; flying laps %d-%d; times in s, then the difference from %s" % (nb, lo, hi, cols[0][0]))
    print("sec  from (x, z)        plan min  " + "  ".join("%-22s" % n for n, _, _, _ in cols))
    print("                                  " + "  ".join("%-22s" % ("n %d" % k) for _, _, k, _ in cols))
    for j in range(nb):
        a, b = bounds[j - 1], bounds[j]
        seg = np.arange(a, b + (len(vp) if b <= a else 0)) % len(vp)
        cells = []
        for i, (n, tt, k, mins) in enumerate(cols):
            vm = np.mean([q[0] for q in mins[j]]) if mins[j] else 0.0
            gm = np.median([q[1] for q in mins[j]]) if mins[j] else 0.0
            d = "" if i == 0 else " %+.2f" % (tt[j] - cols[0][1][j])
            cells.append("%-22s" % ("%6.2f%s v%.1f g%.0f" % (tt[j], d, vm, gm)))
        print("%3d  (%5.0f, %5.0f)  %5.1f     " % (j, path["x"][a], path["z"][a], vp[seg].min()) + "  ".join(cells))
    tot = "  ".join("%-22s" % ("%7.2f%s" % (tt.sum(), "" if i == 0 else " %+.2f" % (tt.sum() - cols[0][1].sum()))) for i, (_, tt, _, _) in enumerate(cols))
    print("lap                               " + tot)


def cmd_offtracks(since):
    import collections
    import re
    rows = []
    for f in sorted(RUNS.glob("explore_*.drive.log")):
        stamp = f.name[8:23]
        if stamp < since:
            continue
        for line in open(f, encoding="utf-8", errors="replace"):
            m = re.match(r"t=\s*([\d.]+) off the road (.*?) at lap distance (\d+)", line)
            if m:
                rows.append((stamp, float(m.group(1)), int(m.group(3)), m.group(2)))
    n = len(list(f for f in RUNS.glob("explore_*.drive.log") if f.name[8:23] >= since))
    print("sessions %d, off-tracks %d (lap distance is the driver's own, not the path's s)" % (n, len(rows)))
    for k, v in sorted(collections.Counter(r[2] // 50 * 50 for r in rows).items(), key=lambda kv: -kv[1])[:15]:
        print("  lap distance %4d to %4d m: %3d" % (k, k + 50, v))
    print("newest:")
    for r in rows[-10:]:
        print("  %s  t %7.1f  %4d m  %s" % r)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("sub", choices=("laps", "timing", "received", "sectors", "offtracks"))
    ap.add_argument("--since", default="", help="offtracks: only sessions from this date (YYYYMMDD)")
    ap.add_argument("logs", nargs="*")
    ap.add_argument("--latest", type=int, default=0)
    ap.add_argument("--laps", default="2-10")
    ap.add_argument("--path", default=str(RUNS / "optimum" / "optimum_path.npz"), help="sectors: the path file whose speed maxima cut the lap")
    a = ap.parse_args()
    lo, hi = (int(x) for x in a.laps.split("-"))
    if a.sub == "offtracks":
        cmd_offtracks(a.since)
        return
    paths = [Path(p) if Path(p).exists() else RUNS / p for p in a.logs]
    if a.latest:
        paths += sorted(RUNS.glob("full_*.csv"), key=lambda p: p.stat().st_mtime)[-a.latest:]
    if not paths:
        sys.exit("no log given")
    if a.sub == "sectors":
        cmd_sectors([(p, load(p)) for p in paths], a.path, lo, hi)
        return
    for p in paths:
        print("== %s" % p.name)
        c = load(p)
        {"laps": lambda: cmd_laps(c, lo, hi), "timing": lambda: cmd_timing(c), "received": lambda: cmd_received(c, lo, hi)}[a.sub]()


if __name__ == "__main__":
    main()
