r"""Build the whole-lap racing line of an accepted `optimum` model again, from the base path and one full telemetry log (no game needed).

Point-mass lap time over the lap, with the car's own envelope measured on the log's laps (`gtr2-mintime.py`); the line is a smooth offset from
the base path, kept inside the road by a margin. The plan's speeds change with the line. With --keep only the named stretches of the new line
are used and the rest stays on the base path (model `optimum-l66`: the stretches that measured faster; docs/optimum-implementation-plan-12.md,
sections 39 and 44). With --new, the stretches are not typed in: the line built before is timed against the base path section by section on laps
driven on both, and the sections that measured faster are taken (gtr2_driving/optimum/linepick.py, plan Passport stage 3). Curvature is smoothed over about 30 m, so gains at a tight chicane are overstated (section 41).
Adds to the standard library: numpy, scipy, numba (pinned in requirements.txt). The run takes a few seconds.

Usage:   scripts\.venv\Scripts\python.exe -I scripts\gtr2-line-build.py --log LOG.csv --base BASE.npz --out LINE.npz [--keep A-B ...] [--check OLD.npz]
Example (L.66): ... --log scripts\gtr2_ui\runs\full_20261216_101738.csv --base scripts\gtr2_ui\runs\optimum\optimum_path.npz
             --keep 3270-620 970-1930 --out line.npz --check scripts\gtr2_ui\runs\optimum\optimum_path_l66.npz
Distances and curvature on the ground (a shifted line keeps the base line's otherwise): ... --base LINE.npz --respace --out EVEN.npz
Keep what driving measured: ... --base BASE.npz --new LINE.npz --old-runs STAMP STAMP --new-runs STAMP STAMP --out KEPT.npz
             (STAMP: a session's run_STAMP.json in scripts\gtr2_ui\runs, which names its logs; a stretch where the new line left the road is not taken)
"""
import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

import numpy as np
from numba import njit
from scipy.interpolate import CubicSpline
from scipy.optimize import minimize

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "gtr2_ui"), str(HERE / "gtr2_driving")]
from gtr2_driving.horizon.lappath import curvature  # noqa: E402
from gtr2_driving.optimum import linepick  # noqa: E402

RUNS = HERE / "gtr2_ui" / "runs"

VMAX = 85.0


def wrap_smooth(a, kernel, w):
    return np.convolve(np.r_[a[-w:], a, a[:w]], kernel, "same")[w:-w]


def kernel(n):
    k = np.hanning(n + 2)[1:-1]
    return k / k.sum()


def central(a):
    return (np.roll(a, -1) - np.roll(a, 1)) / 2


@njit(cache=False)
def profile(k, seg, lat, brk, drv):
    """Point-mass speed on a closed line: tables per m/s, friction ellipse, two passes each way."""
    n = len(k)
    v = np.empty(n)

    def f(table, u):
        i = min(int(u), 89)
        return table[i] + (table[i + 1] - table[i]) * (u - i)
    for i in range(n):
        u = 60.0
        for _ in range(6):
            u = min((f(lat, u) / (abs(k[i]) + 1e-6)) ** 0.5, VMAX)
        v[i] = u
    for _ in range(2):
        for i in range(n):
            j = (i - 1) % n
            r = min(v[j] ** 2 * abs(k[j]) / f(lat, v[j]), 1.0)
            v[i] = min(v[i], (v[j] ** 2 + 2 * f(drv, v[j]) * 1.0 * (1 - r * r) ** 0.5 * seg[j]) ** 0.5)
    for _ in range(2):
        for i in range(n - 1, -1, -1):
            j = (i + 1) % n
            r = min(v[j] ** 2 * abs(k[j]) / f(lat, v[j]), 1.0)
            v[i] = min(v[i], (v[j] ** 2 + 2 * f(brk, v[j]) * (1 - r * r) ** 0.5 * seg[i]) ** 0.5)
    return v


def optimise(path, env, margin, smooth, knots, step=3.0):
    """-> (s, offset, speed on the new line, speed on the base path) on a `step` m grid."""
    length = path["s"][-1] + (path["s"][1] - path["s"][0])
    n = int(length // step)
    s = np.arange(n) * length / n
    q = np.r_[path["s"], length]
    x, z = (CubicSpline(q, np.r_[path[k], path[k][:1]], bc_type="periodic")(s) for k in ("x", "z"))
    left, right = (np.interp(s, path["s"], path[k], period=length) for k in ("room_l", "room_r"))
    ker = kernel(smooth)
    tx, tz = central(x), central(z)
    tn = np.hypot(tx, tz)
    nx, nz = -tz / tn, tx / tn
    u = np.arange(0, 91.0)
    tables = (np.interp(u, env["v"], env["lat"]), np.interp(u, env["v"], env["brake"]), np.interp(u, env["dv"], env["da"]))

    def geometry(o):
        X, Z = x + o * nx, z + o * nz
        dx, dz = central(X), central(Z)
        ax, az = np.roll(X, -1) - 2 * X + np.roll(X, 1), np.roll(Z, -1) - 2 * Z + np.roll(Z, 1)
        k = wrap_smooth((dx * az - dz * ax) / np.maximum(dx * dx + dz * dz, 1e-9) ** 1.5, ker, 12)
        return k, np.hypot(np.roll(X, -1) - X, np.roll(Z, -1) - Z)

    def lap(o):
        k, seg = geometry(o)
        v = profile(k, seg, *tables)
        return k, v, (seg / (0.5 * (v + np.roll(v, -1)))).sum()
    basis = np.zeros((n, knots))
    t = s / length * knots
    for j in range(knots):
        r = np.abs((t - j + knots / 2) % knots - knots / 2)
        basis[:, j] = np.where(r < 1, 2 / 3 - r * r + r ** 3 / 2, np.where(r < 2, (2 - r) ** 3 / 6, 0))
    lo, hi = np.minimum(-(right - margin), 0), np.maximum(left - margin, 0)
    bounds = [(lo[basis[:, j] > 0.01].max(), hi[basis[:, j] > 0.01].min()) for j in range(knots)]
    rate = np.percentile(np.abs(np.diff(geometry(0 * s)[0])), 99.5)

    def cost(c):
        k, _, seconds = lap(basis @ c)
        return seconds + 2e3 * np.sum(np.maximum(np.abs(np.diff(k)) - rate, 0) / rate) * 1e-4

    def cost_and_gradient(c):
        f = cost(c)
        g = np.empty(knots)
        for j in range(knots):
            e = c.copy()
            e[j] += 0.02
            g[j] = (cost(e) - f) / 0.02
        return f, g
    best = minimize(cost_and_gradient, np.zeros(knots), jac=True, method="L-BFGS-B", bounds=bounds, options=dict(maxiter=150)).x
    (_, v0, t0), (_, v1, t1) = lap(0 * s), lap(basis @ best)
    print("point mass: base path %.2f s, new line %.2f s" % (t0, t1))
    return s, basis @ best, v1, v0


def normals(p):
    tx, tz = np.gradient(p["x"]), np.gradient(p["z"])
    tn = np.hypot(tx, tz)
    return tx, tz, tn


def shifted(p, o, x, z, ratio):
    c = dict(p)
    c.update(x=x, z=z, room_l=p["room_l"] - o, room_r=p["room_r"] + o, v_lam=p["v_lam"] * ratio, v=p["v"] * ratio)
    c["kappa"] = p["kappa"] + curvature(p["s"], x, z) - curvature(p["s"], p["x"], p["z"])
    return c


def whole_line(p, s, offset, v_new, v_base):
    length = p["s"][-1] + (p["s"][1] - p["s"][0])
    o = np.interp(p["s"], s, offset, period=length)
    tx, tz, tn = normals(p)
    ratio = wrap_smooth(np.interp(p["s"], s, v_new / v_base, period=length), kernel(7), 9)
    return shifted(p, o, p["x"] - o * tz / tn, p["z"] + o * tx / tn, np.clip(ratio, 0.96, 1.05))


def keep_only(p, new, stretches):
    """The new line in the given stretches (metres, may cross the start line), eased into the base path elsewhere."""
    s, m = p["s"], np.zeros(len(p["s"]))
    for a, b in stretches:
        m[((s >= a) & (s <= b)) if a < b else ((s >= a) | (s <= b))] = 1
    m = wrap_smooth(m, kernel(13), 9)
    tx, tz, tn = normals(p)
    nx, nz = -tz / tn, tx / tn
    o = ((new["x"] - p["x"]) * nx + (new["z"] - p["z"]) * nz) * m
    c = shifted(p, o, p["x"] + o * nx, p["z"] + o * nz, 1.0)
    for k in ("v", "v_lam"):
        c[k] = p[k] * (1 + (new[k] / p[k] - 1) * m)
    return c


def session(stamp, line, cuts, runs=RUNS):
    """({section: median seconds} of a session's flying laps, {sections where it left the road}); line: the path it drove.
    A lap that left the road is not timed in that section or the one after it (the way back)."""
    run = json.loads((runs / ("run_%s.json" % stamp)).read_text(encoding="utf-8"))
    length = line["s"][-1] + (line["s"][1] - line["s"][0])
    off = []      # (lap, section)
    events = runs / run["files"]["events"]
    for m in re.finditer(r"OFFTRACK x=(-?[\d.]+) z=(-?[\d.]+) .*?lap=(\d+)", events.read_text(encoding="utf-8", errors="replace")):
        at = line["s"][int(np.argmin((line["x"] - float(m[1])) ** 2 + (line["z"] - float(m[2])) ** 2))]
        off.append((int(m[3]), next(k for k, (a, b) in enumerate(cuts) if (at - a) % length < ((b - a) % length or length))))
    with open(runs / run["files"]["full"], encoding="utf-8") as f:
        f.readline()
        names = f.readline().strip().split(",")
        cols = [names.index(c) for c in ("t", "opt_s", "lap")]
        rows = []
        for row in f:
            p = row.split(",")
            try:
                rows.append([float(p[i]) for i in cols])
            except (ValueError, IndexError):
                pass
    got = linepick.times(*np.array(rows).T, length, cuts)
    unused = {(lap, (k + j) % len(cuts)) for lap, k in off for j in (0, 1)}
    used = {(lap, k): v for (lap, k), v in got.items() if 1 <= lap <= len(run["laps"]) and (lap, k) not in unused}
    print("session %s: %d laps, off the road at sections %s" % (stamp, len(run["laps"]), sorted({k for _, k in off}) or "none"))
    return {k: float(np.median([v for (_, j), v in used.items() if j == k])) for k in range(len(cuts)) if any(j == k for _, j in used)}, {k for _, k in off}


def measured(args, base):
    """The line of --new in the sections where driving it was faster than the base path."""
    new = dict(np.load(args.new))
    s = base["s"]
    length = s[-1] + (s[1] - s[0])
    cuts = linepick.sections(s, base["kappa"], base["v"])
    old = [session(q, base, cuts)[0] for q in args.old_runs]
    fresh = [session(q, new, cuts) for q in args.new_runs]
    left = set().union(*(q[1] for q in fresh))
    kept, diff = linepick.pick(old, [q[0] for q in fresh], len(cuts), args.gain)
    kept = [k for k in kept if k not in left]
    tx, tz, tn = normals(base)
    offset = (new["x"] - base["x"]) * -tz / tn + (new["z"] - base["z"]) * tx / tn
    for k, (a, b) in enumerate(cuts):
        inside = (s - a) % length < (b - a) % length
        print("section %5.0f to %5.0f m: new line %s s, offset to %.1f m%s" % (a, b, "  --  " if diff[k] is None else "%+.3f" % diff[k], np.abs(offset[inside]).max(), ", taken" if k in kept else ", left the road" if k in left else ""))
    if not kept:
        print("no section measured faster: the base path stays, nothing written")
        return 1
    line = keep_only(base, new, [cuts[k] for k in kept])
    np.savez(args.out, **(linepick.respaced(line) if args.respace else line))
    print("written %s: %d of %d sections from the new line" % (Path(args.out).name, len(kept), len(cuts)))
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--log", help="full telemetry log (full_*.csv) the car's envelope is measured on")
    ap.add_argument("--laps", type=int, nargs=2, default=(3, 6), help="first and last lap used")
    ap.add_argument("--percentile", type=int, default=90, help="envelope percentile")
    ap.add_argument("--base", required=True, help="base optimum_path.npz")
    ap.add_argument("--margin", type=float, default=0.5, help="least room kept to the edge of the road, m")
    ap.add_argument("--smooth", type=int, default=9, help="curvature smoothing, points of 3 m")
    ap.add_argument("--knots", type=int, default=80, help="spline knots round the lap")
    ap.add_argument("--keep", nargs="*", default=[], help="stretches A-B (metres) of the new line to use; default the whole line")
    ap.add_argument("--out", required=True)
    ap.add_argument("--new", help="a line built before: keep it only where driving measured a gain (with --old-runs and --new-runs)")
    ap.add_argument("--old-runs", nargs="+", metavar="STAMP", help="--new: sessions driven on the base path")
    ap.add_argument("--new-runs", nargs="+", metavar="STAMP", help="--new: sessions driven on the new line")
    ap.add_argument("--gain", type=float, default=linepick.GAIN, help="--new: the least gain of a section, s")
    ap.add_argument("--respace", action="store_true", help="space the line's points evenly along itself and measure its distances and curvature on the ground "
                    "(linepick.respaced); alone (no --log, no --new) it does that to --base")
    ap.add_argument("--check", help="compare with this path file; exit 1 if any value differs by more than 1e-6")
    args = ap.parse_args()
    if args.new:
        if not (args.old_runs and args.new_runs):
            ap.error("--new needs --old-runs and --new-runs")
        return measured(args, dict(np.load(args.base)))
    if not args.log:
        if args.respace:
            np.savez(args.out, **linepick.respaced(dict(np.load(args.base))))
            print("written %s: %s respaced" % (Path(args.out).name, Path(args.base).name))
            return 0
        ap.error("--log is needed to build a line")
    spec = importlib.util.spec_from_file_location("mintime", HERE / "gtr2-mintime.py")
    mt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mt)
    env = mt.envelope(mt.ledger.read_log(args.log), tuple(args.laps), args.percentile)
    env["lat"] = np.maximum.accumulate(env["lat"])
    base = dict(np.load(args.base))
    line = whole_line(base, *optimise(base, env, args.margin, args.smooth, args.knots))
    if args.keep:
        line = keep_only(base, line, [tuple(float(v) for v in k.split("-")) for k in args.keep])
    if args.respace:
        line = linepick.respaced(line)
    np.savez(args.out, **line)
    print("written %s: least room left %.2f m, right %.2f m" % (Path(args.out).name, line["room_l"].min(), line["room_r"].min()))
    if args.check:
        old = np.load(args.check)
        worst = max(float(np.abs(line[k] - old[k]).max()) for k in old.files)
        print("largest difference from %s: %.1e" % (Path(args.check).name, worst))
        return 1 if worst > 1e-6 else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
