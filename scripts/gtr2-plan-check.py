r"""Step 4 of docs/third-model-plan.md, offline: the speed profile of the fitted car model along a driven lap's own path, against the speeds
the clean laps delivered on it. No game needed. Needs numpy (pinned). The gate: no planned speed more than 5 percent over what clean laps
delivered, unless the force data show room; the lap estimate against the driven laps and the real pole (1:45.8).

Modes (docs/execution-modes.md): quick (the path of one lap, delivered speeds from three laps), normal (every clean flying lap of the log),
full (the same; reserved).

Usage:  scripts\.venv\Scripts\python.exe -I scripts\gtr2-plan-check.py [--mode quick|normal|full] [--full-log FILE] [--model FILE] [--use 1.0]
"""
import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "gtr2_driving"))
import cargears  # noqa: E402
from horizon import model as hm  # noqa: E402
from horizon import planner  # noqa: E402

STEP = 5.0           # metres between path points
CLEAN_LAPS = (2, 3, 4, 5, 6, 7)      # the clean flying laps of the 2026-12-06 ten-lap session
POLE = 105.8


def read_full(path):
    rows = [r for r in csv.reader(l for l in open(path, encoding="utf-8", errors="replace") if not l.startswith("#"))]
    head = rows[0]
    def f(x):
        try:
            return float(x)
        except ValueError:
            return float("nan")
    a = np.array([[f(x) for x in r] for r in rows[1:]])
    return {k: a[:, i] for i, k in enumerate(head)}


def resample(x, z, step=STEP):
    """points along the path at equal distance: -> s, x, z"""
    d = np.hypot(np.diff(x), np.diff(z))
    s = np.concatenate([[0.0], np.cumsum(d)])
    grid = np.arange(0.0, s[-1], step)
    return grid, np.interp(grid, s, x), np.interp(grid, s, z)


def curvature(s, x, z, span=15.0):
    """signed curvature (1/m; positive turning right as the model's yaw) of a closed path: heading change over `span` metres."""
    n = len(s)
    k = max(1, int(round(span / (s[1] - s[0]) / 2)))
    hx = np.roll(x, -k) - np.roll(x, k)
    hz = np.roll(z, -k) - np.roll(z, k)
    th = np.unwrap(np.arctan2(-hx, -hz))
    th = np.concatenate([th, th[:1]])
    ds = np.diff(s, append=s[-1] + (s[1] - s[0]))
    return np.diff(th) / ds / 1.0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", choices=("quick", "normal", "full"), default="normal")
    ap.add_argument("--full-log", default=str(HERE / "gtr2_ui" / "runs" / "full_20261206_012713.csv"))
    ap.add_argument("--model", default=str(HERE / "gtr2_driving" / "learned" / "4imol_gt_maserati_mc12.horizon_model_sss0all.json"))
    ap.add_argument("--use", type=float, default=1.0, help="share of the model's peak lateral capacity the plan may use")
    ap.add_argument("--path-lap", type=int, default=4, help="the flying lap whose path is used")
    args = ap.parse_args()
    p = json.loads(Path(args.model).read_text())
    car = cargears.load("gt/maserati_mc12")
    d = read_full(args.full_log)
    laps = CLEAN_LAPS[:3] if args.mode == "quick" else CLEAN_LAPS
    m = d["lap"] == args.path_lap
    s, x, z = resample(np.append(d["x"][m], d["x"][m][0]), np.append(d["z"][m], d["z"][m][0]))      # closed: the lap ends where it began
    kap = curvature(s, x, z)
    v = planner.profile(p, car, s, kap, args.use)
    t_plan = planner.lap_time(s, v)
    t_lap = float(d["t"][m][-1] - d["t"][m][0])
    print("path: flying lap %d of %s, %.0f m, %d points; model %s" % (args.path_lap, Path(args.full_log).name, s[-1], len(s), Path(args.model).name))
    print("lap estimate %.1f s (1:%04.1f); the same lap driven %.1f s (1:%04.1f); real pole %.1f s (1:%04.1f); use %.2f of the peak lateral capacity"
          % (t_plan, t_plan - 60, t_lap, t_lap - 60, POLE, POLE - 60, args.use))
    # delivered speeds: per path point, from every clean lap's nearest point on the path
    deliv = []
    for lap in laps:
        ml = d["lap"] == lap
        lx, lz, lv = d["x"][ml], d["z"][ml], np.hypot(d["vx"][ml], d["vz"][ml])
        idx = np.array([int(np.argmin((x - a) ** 2 + (z - b) ** 2)) for a, b in zip(lx[::5], lz[::5])])
        sp = np.full(len(s), np.nan)
        for i, vv in zip(idx, lv[::5]):
            sp[i] = vv if np.isnan(sp[i]) else max(sp[i], vv)
        ok = ~np.isnan(sp)
        deliv.append(np.interp(np.arange(len(s)), np.nonzero(ok)[0], sp[ok]))
    deliv = np.array(deliv)
    best, med = deliv.max(0), np.median(deliv, 0)
    cap = planner.lat_capacity(p, np.maximum(med, 8.0), args.use)
    used = np.minimum(1.5, np.abs(kap) * med ** 2 / cap)
    over = v / np.maximum(best, 1.0)
    print("\nplanned speed against the fastest clean lap (%d laps), per 250 m:" % len(laps))
    print("  from-to m   planned  best driven  ratio  lateral capacity used by the driven laps")
    for lo in range(0, int(s[-1]), 250):
        k = (s >= lo) & (s < lo + 250)
        print("  %4d-%4d   %5.1f    %5.1f       %.2f   %3.0f%%" % (lo, lo + 250, v[k].mean(), best[k].mean(), (v[k] / best[k]).mean(), 100 * used[k].mean()))
    share = float(np.mean(over > 1.05))
    print("\nplanned speed over 1.05 x the best driven: %.0f%% of the path; over 1.15 x: %.0f%%" % (100 * share, 100 * float(np.mean(over > 1.15))))
    big = over > 1.05
    corner = np.abs(kap) > 0.004      # a bend of 250 m radius or tighter
    print("  in bends (curvature over 0.004 /m, %.0f%% of the path) the driven laps used %.0f%% of the model's lateral capacity (median)"
          % (100 * np.mean(corner), 100 * np.median(used[corner])))
    print("  in the bends where the plan is over 1.05 x the best driven: %.0f%% (%d points); in the other bends: %.0f%%"
          % (100 * np.median(used[corner & big]) if (corner & big).any() else float("nan"), int((corner & big).sum()),
             100 * np.median(used[corner & ~big]) if (corner & ~big).any() else float("nan")))
    print("\nskipped: front-axle limits, wind, tyre temperature and wear, the path's own choice (the planner takes the driven line)")


if __name__ == "__main__":
    main()
